#!/usr/bin/env python3
"""Check a written report against indicators.json before it is released.

Usage:
    python check_numbers.py --report report.md --indicators WORKDIR/indicators/indicators.json
                           [--allow 2026,21,90]

Checks (prints PASS/WARN/FAIL lines, exit code 1 on any FAIL):
  1. Every number of 3+ digits (or any percentage) in the text matches a value in
     indicators.json, allowing rounding. Unmatched numbers are listed for a person
     (a WARN: numbers from other sources, such as literature, are legitimate).
  2. The data cut-off date appears in the report.
  3. Required caveats: incomplete recent onset data, fatality ratio denominators,
     no vaccine-effectiveness claim, suspected cases not called a backlog.
  4. No personal-data column names. Names of individuals cannot be detected
     automatically: a person must check.
Works on Markdown, HTML or plain text.
"""
import argparse
import html
import json
import os
import re
import sys


def numbers_in(obj, out):
    if isinstance(obj, bool) or obj is None:
        return
    if isinstance(obj, (int, float)):
        out.add(float(obj))
    elif isinstance(obj, dict):
        for v in obj.values():
            numbers_in(v, out)
    elif isinstance(obj, list):
        if len(obj) > 400 and all(isinstance(x, (int, float)) for x in obj[:50]):
            out.update(float(x) for x in obj)  # daily series: totals are added below
            return
        for v in obj:
            numbers_in(v, out)


def derived(ind):
    """Sums a writer may legitimately quote: totals of daily series over common windows."""
    out = set()
    n = len(ind.get("days", []))
    for k, by_area in ind.get("series", {}).items():
        tot = [sum(v[i] for v in by_area.values()) for i in range(n)]
        out.add(float(sum(tot)))
        for w in (7, 14, 21, 28):
            out.add(float(sum(tot[-w:])))
            out.add(float(sum(tot[-2 * w:-w])))
        for i in range(0, n, 7):
            out.add(float(sum(tot[i:i + 7])))
    # totals by first-level area (area1), which reports often quote
    agg = {}
    for r in ind.get("areas", []):
        x = agg.setdefault(r.get("area1"), {})
        for k, v in r.items():
            if isinstance(v, (int, float)) and not isinstance(v, bool):
                x[k] = x.get(k, 0) + v
    for x in agg.values():
        out |= {float(v) for v in x.values()}
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--report", required=True)
    ap.add_argument("--indicators", required=True)
    ap.add_argument("--allow", default="", help="comma-separated numbers to accept (years, fixed thresholds)")
    a = ap.parse_args()
    raw = open(a.report, encoding="utf-8").read()
    text = html.unescape(re.sub(r"<script.*?</script>|<style.*?</style>|<[^>]+>", " ", raw, flags=re.S | re.I))
    text = re.sub(r"\]\([^)]*\)|https?://\S+|data:\S+", " ", text)  # numbers inside links are not report figures
    ind = json.load(open(a.indicators, encoding="utf-8"))
    known = set()
    numbers_in(ind, known)
    known |= derived(ind)
    # numbers produced by the other shared skills in the same work folder are traceable too
    wd = os.path.dirname(os.path.dirname(os.path.abspath(a.indicators)))
    for rel in ("figures/figures.json", "dq/dq_report.json", "risk/risks.rendered.json", "actions/actions.json"):
        fp = os.path.join(wd, rel)
        if os.path.exists(fp):
            sub = set(); numbers_in(json.load(open(fp, encoding="utf-8")), sub)
            for s in [x for x in json.load(open(fp, encoding="utf-8")).values()] if rel.startswith("figures") else []:
                for n in re.findall(r"\d{1,3}(?:,\d{3})+|\d+(?:\.\d+)?", " ".join(str(v) for v in s.values())):
                    sub.add(float(n.replace(",", "")))
            known |= sub
    allow = {float(x) for x in a.allow.split(",") if x.strip()} | {float(y) for y in range(2000, 2041)} | {100000.0, 1000.0}
    fail = 0

    # 1. numbers
    unmatched = []
    for m in re.finditer(r"(?<![\w.])(\d{1,3}(?:[ ,]\d{3})+|\d+(?:\.\d+)?)(\s?%)?", text):
        s, is_pct = m.group(1), bool(m.group(2))
        v = float(s.replace(",", "").replace(" ", ""))
        if not is_pct and v < 100:
            continue
        if v in allow:
            continue
        tol = 0.051 if is_pct else 0.5
        if not any(abs(v - k) <= tol or (not is_pct and k > 1000 and abs(v - k) / k < 0.0005) for k in known):
            unmatched.append(m.group(0).strip())
    um = sorted(set(unmatched))
    print(("PASS" if not um else "WARN") + f": numbers checked against indicators.json; {len(um)} not found" + (": " + ", ".join(um[:40]) if um else ""))

    # 2. cut-off
    cut = ind["meta"]["cutoff"]
    y, mth, d = cut.split("-")
    months = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
    forms = [cut, f"{int(d)} {months[int(mth) - 1]} {y}", f"{int(d)} {months[int(mth) - 1][:3]}"]
    ok = any(f in text for f in forms)
    print(("PASS" if ok else "FAIL") + f": data cut-off ({cut}) stated")
    fail += not ok

    # 3. caveats
    low = text.lower()
    checks = [
        ("incomplete recent onset data", ind["meta"].get("incomplete_days") and "date_onset" in str(ind.get("completeness")),
         any(w in low for w in ["incomplete", "reporting delay", "not yet reported", "not yet in"])),
        ("fatality ratio given with denominator or not at all", "cfr_all_cases" in ind.get("severity", {}),
         not re.search(r"\b(cfr|case fatality)", low) or any(w in low for w in ["÷", "among cases with", "with an outcome", "denominator", "of confirmed"])),
        ("no vaccine-effectiveness claim", ind.get("vaccination") is not None,
         not re.search(r"vaccine (effectiveness|efficacy) (is|was|of) \d|vaccine (is|was) \d+% effective", low)),
        ("suspected cases not called a backlog", ind["counts"]["suspected"] > 0, "backlog" not in low or "not a backlog" in low or "not a laboratory backlog" in low),
    ]
    for name, applies, passed in checks:
        if applies:
            print(("PASS" if passed else "FAIL") + f": {name}")
            fail += not passed
    # 4. identifiers
    if re.search(r"\b(case_name|contact_name|named_by)\b", raw):
        print("FAIL: a personal-data column name appears in the report")
        fail += 1
    else:
        print("PASS: no personal-data column names")
    print("Names of individuals cannot be checked here; a person must confirm none are present before release.")
    sys.exit(1 if fail else 0)


if __name__ == "__main__":
    main()
