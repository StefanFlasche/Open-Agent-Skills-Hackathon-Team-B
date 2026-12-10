#!/usr/bin/env python3
"""Inspect an outbreak dataset and propose a mapping to the canonical schema.

Usage:
    python inspect_data.py <file-or-folder> [more files ...] --out mapping.suggested.json

Accepts .xlsx/.xls workbooks (every sheet), .csv files and .geojson boundary
files. Prints, for each table, its columns with type, share missing and a few
example values, then writes a suggested mapping file. Review and edit that file
before running prepare_data.py: the suggestion is a guess from column names.

Prints value counts for coded columns only, never names or identifiers.
"""
import argparse
import json
import os
import re
import sys

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
SCHEMA = json.load(open(os.path.join(HERE, "..", "references", "schema.json"), encoding="utf-8"))
PII_HINTS = re.compile(r"name|phone|address|email|passport|named_by|^from$|^to$|^id$|_id$|^id_|identifier", re.I)  # names, contact details and record ids


def norm(s):
    return re.sub(r"[^a-z0-9]+", "_", str(s).strip().lower()).strip("_")


def guess_table(sheet_name, columns):
    n = norm(sheet_name)
    for table, spec in SCHEMA["tables"].items():
        if n in spec["sheet_synonyms"]:
            return table
    # fall back on columns: the table whose required columns match best
    best, score = None, 0
    cols = {norm(c) for c in columns}
    for table, spec in SCHEMA["tables"].items():
        hits = sum(1 for canon in spec["columns"] if cols & set(spec["columns"][canon]))
        if hits > score:
            best, score = table, hits
    return best if score >= 3 else None


def guess_columns(table, columns):
    spec = SCHEMA["tables"][table]["columns"]
    out, used = {}, set()
    for canon, syns in spec.items():
        for c in columns:
            if c in used:
                continue
            if norm(c) in syns:
                out[canon] = c
                used.add(c)
                break
    return out


def describe(df, name):
    print(f"\n## {name}: {len(df):,} rows x {df.shape[1]} columns")
    for c in df.columns:
        s = df[c]
        miss = 100 * s.isna().mean()
        nun = s.nunique(dropna=True)
        if PII_HINTS.search(str(c)):
            ex = "(possible personal data: values not shown)"
        elif nun <= 25:
            ex = ", ".join(f"{k!r}:{v}" for k, v in s.value_counts().head(25).items())
        else:
            ex = ", ".join(repr(v) for v in s.dropna().astype(str).unique()[:4]) + f" ... ({nun:,} distinct)"
        print(f"  - {c} [{s.dtype}] missing {miss:.1f}% | {ex}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("paths", nargs="+")
    ap.add_argument("--out", default="mapping.suggested.json")
    a = ap.parse_args()

    files = []
    for p in a.paths:
        if os.path.isdir(p):
            files += [os.path.join(p, f) for f in sorted(os.listdir(p))]
        else:
            files.append(p)
    out_dir = os.path.dirname(os.path.abspath(a.out))
    rel = lambda p: os.path.relpath(os.path.abspath(p), out_dir).replace("\\", "/")

    mapping = {"place": "", "country": "", "disease": "", "issuer": "",
               "labels": {"area1": "Area level 1", "area2": "Area level 2"},
               "tables": {}, "boundaries": None,
               "options": {"dayfirst": False, "fix_swapped_onset_report": True, "dedup_min_agree": 6,
                           "case_classes": ["confirmed"], "reference_totals": {}}}
    for f in files:
        ext = os.path.splitext(f)[1].lower()
        if ext in (".xlsx", ".xls", ".xlsm"):
            sheets = pd.read_excel(f, sheet_name=None, dtype=object)
        elif ext == ".csv":
            sheets = {os.path.splitext(os.path.basename(f))[0]: pd.read_csv(f, dtype=object)}
        elif ext in (".geojson", ".json"):
            gj = json.load(open(f, encoding="utf-8"))
            if gj.get("type") != "FeatureCollection":
                continue
            props = list(gj["features"][0]["properties"].keys())
            print(f"\n## boundaries {os.path.basename(f)}: {len(gj['features'])} features, properties {props}")
            area_field = next((p for p in props if norm(p) in SCHEMA["tables"]["linelist"]["columns"]["area2"]), None)
            if area_field and (mapping["boundaries"] is None or len(gj["features"]) > mapping["boundaries"].get("_n", 0)):
                mapping["boundaries"] = {"file": rel(f), "area2_field": area_field, "_n": len(gj["features"]),
                                         "area1_field": next((p for p in props if norm(p) in SCHEMA["tables"]["linelist"]["columns"]["area1"]), None),
                                         "population_field": next((p for p in props if norm(p) == "population"), None)}
            continue
        else:
            continue
        for sheet, df in sheets.items():
            describe(df, f"{os.path.basename(f)} / {sheet}")
            t = guess_table(sheet, df.columns)
            if t and t not in mapping["tables"]:
                mapping["tables"][t] = {"file": rel(f), "sheet": sheet if ext != ".csv" else None,
                                        "columns": guess_columns(t, df.columns)}
    if mapping["boundaries"]:
        mapping["boundaries"].pop("_n", None)
    ll = mapping["tables"].get("linelist", {}).get("columns", {})
    for k, lab in (("area1", "area1"), ("area2", "area2")):
        if k in ll:
            mapping["labels"][lab] = ll[k].replace("_", " ").capitalize()
    json.dump(mapping, open(a.out, "w", encoding="utf-8"), indent=2)
    print(f"\nSuggested mapping written to {a.out}")
    print("Tables recognised:", ", ".join(mapping["tables"]) or "none")
    missing = [c for c in SCHEMA["tables"]["linelist"]["required"] if c not in ll]
    if missing:
        print("WARNING: line list columns not recognised, map them by hand:", ", ".join(missing))
    print("Fill in place, disease and issuer, check every column, then run prepare_data.py.")


if __name__ == "__main__":
    sys.exit(main())
