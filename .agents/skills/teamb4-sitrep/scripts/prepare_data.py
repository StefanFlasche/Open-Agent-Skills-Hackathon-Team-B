#!/usr/bin/env python3
"""Map an outbreak dataset to the canonical schema, clean it, de-duplicate it and
report data quality at each stage.

Usage:
    python prepare_data.py --mapping mapping.json --out OUTDIR

Writes:
    OUTDIR/clean/<table>.csv     canonical tables, no personal names
    OUTDIR/clean/manifest.json   metadata every downstream skill reads
    OUTDIR/dq/dq_report.json     the same checks on received, standardised and de-duplicated data
    OUTDIR/dq/dq_report.md       the same, for people

The mapping file is described in ../references/mapping-format.md. Paths in it
are relative to the mapping file. Only pandas and numpy are needed.
"""
import argparse
import difflib
import itertools
import json
import os
import re
import sys
import unicodedata
import warnings
from datetime import datetime

import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")
HERE = os.path.dirname(os.path.abspath(__file__))
SCHEMA = json.load(open(os.path.join(HERE, "..", "references", "schema.json"), encoding="utf-8"))
DATE_COLS = ["date_onset", "date_report", "date_test", "date_admission", "date_outcome",
             "date_first_contact", "date_last_contact", "date_vaccination"]
CODED = {"classification": "classification", "sex": "sex", "outcome": "outcome", "vaccination_status": "vaccination_status"}
KEY_FIELDS = ["date_onset", "date_report", "age", "sex"]
DEDUP_KEYS = [
    ["id"],
    ["name", "area2"],
    ["area2", "classification", "age", "sex", "date_onset", "date_report"],
    ["area2", "classification", "age", "sex", "date_onset", "date_test"],
    ["area2", "classification", "age", "date_report", "date_test", "date_outcome"],
    ["area2", "classification", "sex", "date_onset", "date_test", "date_outcome"],
    ["area2", "classification", "age", "sex", "date_report", "date_test"],
]


# ---------------------------------------------------------------- helpers
def normkey(v):
    s = unicodedata.normalize("NFKD", str(v)).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", " ", s.lower()).strip()


def vocab_lookup(kind):
    table = {}
    for code, syns in SCHEMA["values"][kind].items():
        table[normkey(code)] = code
        for s in syns:
            table[normkey(s)] = code
    return table


VOCAB = {k: vocab_lookup(k) for k in SCHEMA["values"]}


def recode(series, kind):
    lut = VOCAB[kind]
    return series.map(lambda v: v if pd.isna(v) else lut.get(normkey(v), np.nan))


def parse_age(v):
    if pd.isna(v):
        return np.nan
    if isinstance(v, (int, float, np.integer, np.floating)):
        return float(v)
    s = str(v).strip().lower()
    m = re.search(r"(\d+(?:[.,]\d+)?)", s)
    if not m:
        return np.nan
    x = float(m.group(1).replace(",", "."))
    if re.search(r"\b(m|mo|mos|month|months|mois)\b", s):
        x = x / 12
    elif re.search(r"\b(w|wk|wks|week|weeks)\b", s):
        x = x / 52
    return np.floor(x)


def clean_id(v):
    if pd.isna(v):
        return np.nan
    if isinstance(v, (int, np.integer)) or (isinstance(v, (float, np.floating)) and float(v).is_integer()):
        return str(int(v))
    s = re.sub(r"\.0+$", "", str(v).strip())
    d = re.sub(r"\D", "", s).lstrip("0")
    return d or s


def parse_dates(s, dayfirst=False):
    if pd.api.types.is_datetime64_any_dtype(s):
        return s.dt.normalize()
    num = pd.to_numeric(s, errors="coerce")
    excel = num.between(20000, 80000)
    out = pd.to_datetime(s.where(~excel), errors="coerce", format="mixed", dayfirst=dayfirst)
    out = out.where(~excel, pd.to_datetime("1899-12-30") + pd.to_timedelta(num.where(excel), unit="D"))
    return pd.to_datetime(out, errors="coerce").dt.normalize()


def read_table(spec, base):
    path = os.path.join(base, spec["file"])
    ext = os.path.splitext(path)[1].lower()
    if ext == ".csv":
        df = pd.read_csv(path, dtype=object)
    else:
        df = pd.read_excel(path, sheet_name=spec.get("sheet") or 0, dtype=object)
    cols = {canon: src for canon, src in spec["columns"].items() if src}
    missing = [src for src in cols.values() if src not in df.columns]
    if missing:
        sys.exit(f"Columns not found in {spec['file']}/{spec.get('sheet')}: {missing}")
    return df[list(cols.values())].rename(columns={v: k for k, v in cols.items()}).reset_index(drop=True)


# ---------------------------------------------------------------- data quality checks (one stage)
def dq_checks(df, areas_valid, label):
    """The same checks whatever the stage, so stages can be compared."""
    r = {"stage": label, "rows": int(len(df))}
    r["exact_duplicate_rows"] = int(df.astype(str).duplicated().sum())
    for col, kind in CODED.items():
        if col not in df:
            continue
        s = df[col].dropna()
        cat = s.map(lambda v: VOCAB[kind].get(normkey(v)))
        dominant = {c: s[cat == c].value_counts().index[0] for c in cat.dropna().unique()}
        r[f"{col}_variant_spellings"] = int(sum(1 for v, c in zip(s, cat) if c is not None and v != dominant[c]))
        r[f"{col}_unrecognised"] = int(cat.isna().sum())
    if "age" in df:
        def bad(v):
            if isinstance(v, (int, float, np.integer, np.floating)):
                return not (float(v).is_integer() and 0 <= v <= 120)
            return re.fullmatch(r"\d{1,3}", str(v).strip()) is None or int(str(v).strip()) > 120
        r["age_not_clean_number"] = int(df.age.dropna().map(bad).sum())
    if "id" in df:
        r["id_format_noise"] = int(df.id.dropna().map(
            lambda v: not (isinstance(v, (int, float, np.integer, np.floating)) and float(v).is_integer())
            and re.fullmatch(r"[1-9][0-9]*", str(v)) is None).sum())
    if "area2" in df and areas_valid:
        r["area2_not_recognised"] = int((~df.area2.dropna().isin(areas_valid)).sum())
    dcols = [c for c in DATE_COLS if c in df]
    r["date_columns_as_text"] = int(sum(df[c].dropna().map(lambda v: isinstance(v, str)).any() for c in dcols))
    parsed = {c: parse_dates(df[c]) for c in dcols}
    r["dates_unparseable"] = int(sum((df[c].notna() & parsed[c].isna()).sum() for c in dcols))
    seq = [("date_onset", "date_report"), ("date_report", "date_test"), ("date_onset", "date_admission"),
           ("date_admission", "date_outcome"), ("date_onset", "date_outcome"), ("date_first_contact", "date_last_contact")]
    for a, b in seq:
        if a in parsed and b in parsed:
            r[f"{a}_after_{b}"] = int((parsed[a] > parsed[b]).sum())
    if "date_report" in parsed:
        vc = parsed["date_report"].value_counts().sort_index()
        heaps = []
        for d, n in vc.items():
            nb = [vc.get(d + pd.Timedelta(days=k), np.nan) for k in (-3, -2, -1, 1, 2, 3)]
            med = np.nanmedian(nb) if not all(np.isnan(nb)) else np.nan
            if med and not np.isnan(med) and n > 1.4 * med and n - med >= 50:
                heaps.append({"date": str(d.date()), "count": int(n), "typical": int(round(med))})
        r["report_date_heaps"] = heaps
    r["missing_pct"] = {c: round(100 * df[c].isna().mean(), 1) for c in KEY_FIELDS + ["outcome", "classification"] if c in df}
    if {"outcome", "date_outcome"} <= set(df):
        r["outcome_blank_but_dated"] = int((df.outcome.isna() & df.date_outcome.notna()).sum())
        r["outcome_without_date"] = int((df.outcome.notna() & df.date_outcome.isna()).sum())
    if {"hospital", "date_admission"} <= set(df):
        r["hospital_without_admission_date"] = int((df.hospital.notna() & df.date_admission.isna()).sum())
    if "classification" in df:
        cls = recode(df.classification, "classification")
        r["by_classification"] = {k: int(v) for k, v in cls.value_counts().items()}
        if "outcome" in df:
            r["deaths_not_ruled_out"] = int(((recode(df.outcome, "outcome") == "died") & (cls != "not_a_case")).sum())
    return r


# ---------------------------------------------------------------- de-duplication
def dedup(ll, min_agree):
    """Staged duplicate matching: rows are one record when they share a blocking
    key, agree on every column where both have a value, and have at least
    `min_agree` such columns. Merged records take the first non-blank value."""
    ll = ll.reset_index(drop=True)
    parent = list(range(len(ll)))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    vals = ll.astype(object).where(ll.notna(), None).values
    cols = list(ll.columns)
    soft = {cols.index(c): c for c in ("id", "name") if c in cols}

    def soft_equal(kind, a, b):
        # identifiers tolerate typing errors: one character for names, transposed digits for ids
        if kind == "id":
            return sorted(str(a)) == sorted(str(b))
        a, b = normkey(a), normkey(b)
        return a == b or (abs(len(a) - len(b)) <= 1 and difflib.SequenceMatcher(None, a, b).ratio() >= 0.9)

    def compatible(i, j):
        n = 0
        for k, (a, b) in enumerate(zip(vals[i], vals[j])):
            if a is None or b is None:
                continue
            if k in soft:
                if not soft_equal(soft[k], a, b):
                    return False
                continue  # identifiers do not count towards the agreement threshold
            if a != b:
                return False
            n += 1
        return n >= min_agree

    stages = []
    for ks in DEDUP_KEYS:
        if not set(ks) <= set(ll.columns):
            continue
        merged = 0
        for _, g in ll.dropna(subset=ks).groupby(ks, sort=False):
            if len(g) < 2:
                continue
            for i, j in itertools.combinations(list(g.index), 2):
                if find(i) != find(j) and compatible(i, j):
                    parent[find(j)] = find(i)
                    merged += 1
        stages.append({"key": ks, "merged": merged})
    ll["_grp"] = [find(i) for i in range(len(ll))]
    out = ll.groupby("_grp", sort=False).first().reset_index(drop=True)
    return out, stages


# ---------------------------------------------------------------- area names
def area_fixer(valid):
    valid = [v for v in valid if isinstance(v, str)]
    by_key = {normkey(v): v for v in valid}
    keys = list(by_key)

    def fix(v):
        if pd.isna(v):
            return v
        if v in valid:
            return v
        k = normkey(v)
        if k in by_key:
            return by_key[k]
        m = difflib.get_close_matches(k, keys, n=1, cutoff=0.75)
        return by_key[m[0]] if m else str(v).strip()
    return fix


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--mapping", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    M = json.load(open(a.mapping, encoding="utf-8"))
    base = os.path.dirname(os.path.abspath(a.mapping))
    opt = {"dayfirst": False, "fix_swapped_onset_report": True, "dedup_min_agree": 6, "case_classes": ["confirmed"], **M.get("options", {})}
    os.makedirs(os.path.join(a.out, "clean"), exist_ok=True)
    os.makedirs(os.path.join(a.out, "dq"), exist_ok=True)
    # the work folder holds record-level rows (names dropped, record ids kept): keep it out of version control
    if not os.path.exists(os.path.join(a.out, ".gitignore")):
        with open(os.path.join(a.out, ".gitignore"), "w", encoding="utf-8") as f:
            f.write("# record-level working files: do not commit\n*\n")
    log, flags = [], []

    T = {t: read_table(spec, base) for t, spec in M["tables"].items() if spec and spec.get("file")}
    if "linelist" not in T:
        sys.exit("The mapping has no line list table.")

    # canonical list of areas: population, then boundaries, then the line list itself
    geo = M.get("boundaries")
    area_map = {}
    if "population" in T and "area2" in T["population"]:
        p = T["population"]
        for _, row in p.drop_duplicates("area2").iterrows():
            area_map[str(row.area2).strip()] = str(row.area1).strip() if "area1" in p and pd.notna(row.get("area1")) else None
    if geo and geo.get("file"):
        gj = json.load(open(os.path.join(base, geo["file"]), encoding="utf-8"))
        for f in gj["features"]:
            pr = f["properties"]
            nm = str(pr[geo["area2_field"]]).strip()
            a1 = pr.get(geo.get("area1_field")) if geo.get("area1_field") else None
            if nm not in area_map or area_map[nm] is None:
                area_map[nm] = a1
    if not area_map:
        vc = T["linelist"].area2.dropna().astype(str).str.strip().value_counts()
        area_map = {k: None for k in vc[vc >= max(5, 0.001 * len(T["linelist"]))].index}
        flags.append("No population or boundary file: the area list was taken from the line list itself.")
    areas_valid = sorted(area_map)
    ll_received = T["linelist"].copy()
    stage_received = dq_checks(ll_received, areas_valid, "received")

    # ---- standardise the line list
    ll = T["linelist"].copy()
    fix_area = area_fixer(areas_valid)
    if "name" in ll:
        ll["name"] = ll.name.map(lambda v: re.sub(r"\s+", " ", str(v)).strip() if pd.notna(v) else v)
    if "id" in ll:
        new = ll.id.map(clean_id)
        log.append({"column": "id", "changed": int((new.astype(str) != ll.id.astype(str)).sum() - (ll.id.isna()).sum()), "how": "digits only, leading zeros and '.0' removed"})
        ll["id"] = new
    for col, kind in CODED.items():
        if col in ll:
            new = recode(ll[col], kind)
            unrec = ll[col].notna() & new.isna()
            if unrec.any():
                ex = ll.loc[unrec, col].astype(str).value_counts().head(5).to_dict()
                flags.append(f"{col}: {int(unrec.sum())} values not recognised, set to blank (most common: {ex}). Add them to references/schema.json if they have a meaning.")
            log.append({"column": col, "changed": stage_received.get(f"{col}_variant_spellings", 0), "how": "variant spellings mapped to one canonical code"})
            ll[col] = new
    if "age" in ll:
        new = ll.age.map(parse_age)
        out_range = new.notna() & ~new.between(0, 120)
        new = new.where(~out_range)
        log.append({"column": "age", "changed": int((ll.age.notna() & (ll.age.astype(str).str.strip() != new.map(lambda x: '' if pd.isna(x) else str(int(x))))).sum()), "how": "number extracted, months and weeks converted, outside 0-120 blanked"})
        if out_range.any():
            flags.append(f"age: {int(out_range.sum())} values outside 0-120 set to blank.")
        ll["age"] = new
    for c in ["area1", "area2", "hospital"]:
        if c in ll:
            ll[c] = ll[c].map(lambda v: re.sub(r"\s+", " ", str(v)).strip() if pd.notna(v) else v)
    if "area2" in ll:
        new = ll.area2.map(fix_area)
        log.append({"column": "area2", "changed": int((ll_received.area2.notna() & (new != ll_received.area2)).sum()), "how": "matched to the area list (case, spaces, close spelling)"})
        ll["area2"] = new
        bad = ~ll.area2.isin(areas_valid) & ll.area2.notna()
        if bad.any():
            flags.append(f"area2: {int(bad.sum())} records with an area not in the area list: {ll.loc[bad, 'area2'].value_counts().head(5).to_dict()}")
        if any(area_map.values()):
            want = ll.area2.map(area_map)
            if "area1" in ll:
                wrong = want.notna() & (ll.area1 != want)
                log.append({"column": "area1", "changed": int(wrong.sum()), "how": "set from the area2 to area1 lookup"})
            ll["area1"] = want.where(want.notna(), ll.get("area1"))
    for c in [c for c in DATE_COLS if c in ll]:
        new = parse_dates(ll[c], opt["dayfirst"])
        bad = ll[c].notna() & new.isna()
        if bad.any():
            flags.append(f"{c}: {int(bad.sum())} values could not be read as dates and were set to blank.")
        ll[c] = new
    if opt["fix_swapped_onset_report"] and {"date_onset", "date_report"} <= set(ll):
        sw = ll.date_onset > ll.date_report
        if sw.any():
            ll.loc[sw, ["date_onset", "date_report"]] = ll.loc[sw, ["date_report", "date_onset"]].values
            log.append({"column": "date_onset/date_report", "changed": int(sw.sum()), "how": "swapped where onset was after reporting"})
    if opt.get("blank_impossible_report_dates", True) and {"date_report", "date_test"} <= set(ll):
        bad = ll.date_report > ll.date_test
        if bad.any():
            ll.loc[bad, "date_report"] = pd.NaT
            log.append({"column": "date_report", "changed": int(bad.sum()), "how": "blanked where reporting was after testing (impossible; true date unknown)"})
    for h in stage_received.get("report_date_heaps", []):
        flags.append(f"Reporting dates pile up on {h['date']} ({h['count']:,} records against about {h['typical']:,} on nearby days): "
                     "possible batch entry. Counts by reporting date around that day are unreliable.")
    stage_std = dq_checks(ll, areas_valid, "standardised")

    # ---- de-duplicate
    co, dstages = dedup(ll, int(opt["dedup_min_agree"]))
    stage_dedup = dq_checks(co, areas_valid, "deduplicated")
    if stage_dedup["exact_duplicate_rows"]:
        flags.append(f"{stage_dedup['exact_duplicate_rows']} exact duplicate record(s) remain after de-duplication: they share no blocking key "
                     "(typically no id, name or age). Left in; check by hand.")

    # ---- other tables
    clean = {}
    for t, df in T.items():
        if t == "linelist":
            continue
        df = df.copy()
        if "area2" in df:
            df["area2"] = df.area2.map(lambda v: re.sub(r"\s+", " ", str(v)).strip() if pd.notna(v) else v).map(fix_area)
            if any(area_map.values()):
                df["area1"] = df.area2.map(area_map).where(lambda s: s.notna(), df.get("area1"))
        for c in [c for c in df.columns if c.startswith("date")]:
            df[c] = parse_dates(df[c], opt["dayfirst"])
        for c in ["population", "alerts", "investigated", "validated", "doses", "beds", "longitude", "latitude", "age"]:
            if c in df:
                df[c] = pd.to_numeric(df[c], errors="coerce")
        if t == "population" and "age_group" in df:
            df["age_group"] = df.age_group.astype(str).str.replace(r"\s+", "", regex=True)
        if t == "contacts":
            if "status" in df:
                df["status"] = recode(df.status, "contact_status")
            if "became_case" in df:
                df["became_case"] = recode(df.became_case, "boolean").map({"true": True, "false": False})
            if "sex" in df:
                df["sex"] = recode(df.sex, "sex")
        if t == "serosurvey" and "result" in df:
            df["result"] = recode(df.result, "sero_result")
        clean[t] = df
    # serosurvey: link to contacts by name, then drop names
    if "serosurvey" in clean and "contact_name" in clean["serosurvey"] and "contacts" in clean and {"contact_name", "became_case"} <= set(clean["contacts"]):
        bc = clean["contacts"].dropna(subset=["contact_name"]).drop_duplicates("contact_name").set_index("contact_name").became_case
        s = clean["serosurvey"]
        s["notified_as_case"] = s.contact_name.map(bc)
    for t in clean:
        clean[t] = clean[t].drop(columns=[c for c in ("contact_name", "named_by", "name") if c in clean[t]])
        clean[t].to_csv(os.path.join(a.out, "clean", f"{t}.csv"), index=False)
    co_out = co.drop(columns=[c for c in ("name",) if c in co])
    co_out.to_csv(os.path.join(a.out, "clean", "linelist.csv"), index=False)

    # ---- manifest
    rd = co.date_report.dropna() if "date_report" in co else pd.Series(dtype="datetime64[ns]")
    geo_out = None
    if geo and geo.get("file"):
        geo_out = {**geo, "file": os.path.relpath(os.path.join(base, geo["file"]), os.path.join(a.out, "clean")).replace("\\", "/")}
    manifest = {
        "created": datetime.now().isoformat(timespec="seconds"),
        "place": M.get("place", ""), "country": M.get("country", ""), "disease": M.get("disease", ""), "issuer": M.get("issuer", ""),
        "labels": M.get("labels", {"area1": "Area level 1", "area2": "Area level 2"}),
        "sources": sorted({spec["file"] for spec in M["tables"].values() if spec and spec.get("file")}),
        "tables": {t: int(len(df)) for t, df in {"linelist": co_out, **clean}.items()},
        "columns": {t: list(df.columns) for t, df in {"linelist": co_out, **clean}.items()},
        "boundaries": geo_out,
        "areas": [{"area2": k, "area1": v} for k, v in sorted(area_map.items())],
        "date_report_range": [str(rd.min().date()), str(rd.max().date())] if len(rd) else None,
        "suggested_cutoff": str(rd.max().date()) if len(rd) else None,
        "options": opt,
        "reference_totals": opt.get("reference_totals", {}),
        "dedup": {"rows_in": int(len(ll)), "records_out": int(len(co)), "removed": int(len(ll) - len(co)), "stages": dstages,
                  "rule": f"rows sharing a blocking key, agreeing wherever both have a value, with at least {opt['dedup_min_agree']} such columns"},
    }
    json.dump(manifest, open(os.path.join(a.out, "clean", "manifest.json"), "w", encoding="utf-8"), indent=2, default=str)

    # ---- data quality report
    stages = [stage_received, stage_std, stage_dedup]
    rep = {"stages": stages, "changes": log, "flags": flags, "dedup": manifest["dedup"], "reference_totals": manifest["reference_totals"]}
    json.dump(rep, open(os.path.join(a.out, "dq", "dq_report.json"), "w", encoding="utf-8"), indent=2, default=str)
    write_md(rep, os.path.join(a.out, "dq", "dq_report.md"))

    cls = stage_dedup.get("by_classification", {})
    print(f"rows in {len(ll):,} -> records {len(co):,} ({len(ll) - len(co):,} duplicates removed)")
    print("by classification:", cls, "| deaths (not ruled out):", stage_dedup.get("deaths_not_ruled_out"))
    if manifest["reference_totals"]:
        print("reference totals:", manifest["reference_totals"])
    for f in flags:
        print("FLAG:", f)
    print(f"wrote {a.out}/clean/ and {a.out}/dq/")


def write_md(rep, path):
    S = rep["stages"]
    keys = []
    for s in S:
        for k in s:
            if k not in keys and k not in ("stage",):
                keys.append(k)

    def show(v):
        if isinstance(v, dict):
            return ", ".join(f"{k} {x}" for k, x in v.items()) or "–"
        if isinstance(v, list):
            return "; ".join(f"{h['date']}: {h['count']} vs ~{h['typical']}" for h in v) or "none"
        return f"{v:,}" if isinstance(v, int) else str(v)
    lines = ["# Data quality report", "", "The same checks on the line list as received, after standardising codes, names and dates, and after de-duplication.", "",
             "| Check | Received | Standardised | De-duplicated |", "|---|---|---|---|"]
    for k in keys:
        lines.append(f"| {k.replace('_', ' ')} | " + " | ".join(show(s.get(k, '–')) for s in S) + " |")
    lines += ["", "## Changes made", "", "| Column | Values changed | How |", "|---|---|---|"]
    lines += [f"| {c['column']} | {c['changed']:,} | {c['how']} |" for c in rep["changes"]]
    d = rep["dedup"]
    lines += ["", "## De-duplication", "", f"{d['rows_in']:,} rows to {d['records_out']:,} records ({d['removed']:,} removed). Rule: {d['rule']}.", "",
              "| Blocking key | Pairs merged |", "|---|---|"] + [f"| {' + '.join(s['key'])} | {s['merged']:,} |" for s in d["stages"]]
    if rep["reference_totals"]:
        lines += ["", "## Reference totals supplied", "", ", ".join(f"{k}: {v:,}" for k, v in rep["reference_totals"].items())]
    lines += ["", "## Flags for a person to check", ""] + ([f"- {f}" for f in rep["flags"]] or ["- none"])
    open(path, "w", encoding="utf-8").write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
