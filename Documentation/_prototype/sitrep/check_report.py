#!/usr/bin/env python3
"""Check a built SitRep HTML file. Exit code 1 if any check fails.

Usage:

    python3 check_report.py --html sitrep.html --indicators indicators.json --narrative narrative.md
        [--data <data-scenario-B folder>] [--max-kb 2048]

Checks (IDs from Documentation/SitRep/Specification.md):
  A1  one file, under the size limit
  A2  nothing loaded from outside the file
  A6  every tagged figure in the page matches the indicators file
  NAR-3 no figure typed by hand in the narrative
  A7  no name from the workbook appears in the page or the indicators file (needs --data, pandas, openpyxl)
  plus: cut-off, status line, content security policy and incomplete-period labels are present

Standard library only, except A7. PROTOTYPE.
"""
import argparse
import glob
import html
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # this script's own folder, for build_report
from build_report import PLACEHOLDER, Refs, long_date  # noqa: E402

ALLOWED_TYPED = ["H5N12", "100,000"]
results = []


def record(cid, ok, detail):
    results.append((cid, ok, detail))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--html", required=True)
    ap.add_argument("--indicators", required=True)
    ap.add_argument("--narrative", required=True)
    ap.add_argument("--data")
    ap.add_argument("--max-kb", type=int, default=2048)
    a = ap.parse_args()
    page = open(a.html, encoding="utf-8").read()
    data = json.load(open(a.indicators, encoding="utf-8"))
    refs = Refs(data)

    # A1
    kb = len(page.encode("utf-8")) / 1024
    record("A1 size", kb <= a.max_kb, f"{kb:.0f} KB (limit {a.max_kb} KB)")

    # A2: anything that could load from outside
    patterns = {
        "address with a scheme or //": r"""(?:src|href|action|poster|data|xlink:href)\s*=\s*["']?\s*(?:[a-z][a-z0-9+.-]*:)?//""",
        "css url() or @import": r"url\(|@import",
        "script network call": r"\bfetch\s*\(|XMLHttpRequest|WebSocket|EventSource|sendBeacon|importScripts|\bimport\s*\(",
        "external element": r"<(?:link|iframe|object|embed|base|audio|video|source)\b|<script[^>]*\bsrc\b",
        "any http(s) address": r"https?://",
    }
    hits = {k: len(re.findall(p, page, flags=re.I)) for k, p in patterns.items()}
    record("A2 nothing loaded from outside", not any(hits.values()), "; ".join(f"{k}: {v}" for k, v in hits.items() if v) or "no external references")
    record("CSP present", "Content-Security-Policy" in page and "default-src 'none'" in page, "meta policy with default-src 'none'")

    # A6: tagged figures
    tagged = re.findall(r'<span data-ref="([^"]+)">([^<]*)</span>', page)
    wrong = []
    for ref, shown in tagged:
        ref, shown = html.unescape(ref), html.unescape(shown)
        try:
            expect = refs.text(ref)
        except Exception as err:  # noqa: BLE001
            wrong.append(f"{ref}: cannot resolve ({err!r})")
            continue
        if shown != expect:
            wrong.append(f"{ref}: page shows {shown!r}, indicators file gives {expect!r}")
    record("A6 figures match the indicators file", not wrong and len(tagged) > 0, f"{len(tagged)} tagged figures checked" + ("; " + "; ".join(wrong[:5]) if wrong else ""))

    # NAR-3: digits typed in the narrative
    narr = re.sub(r"<!--.*?-->", "", open(a.narrative, encoding="utf-8").read(), flags=re.S)
    placeholders = PLACEHOLDER.findall(narr)
    bare = PLACEHOLDER.sub("", narr)
    for token in ALLOWED_TYPED + [r["age_group"] for r in data["by_age_group"]]:
        bare = bare.replace(token, "")
    typed = sorted({m.group(0) for m in re.finditer(r"\S*\d\S*", bare)})
    record("NAR-3 no typed figures in the narrative", not typed, f"{len(placeholders)} placeholders; typed figures: {typed or 'none'}")

    # required content
    m = data["meta"]
    head = page[: page.find("<main")]
    record("CON-3 cut-off in the header", long_date(m["cut_off"]) in re.sub(r"<[^>]+>", "", head), long_date(m["cut_off"]))
    record("CON-4 status line", "DRAFT FOR REVIEW" in head or "REVIEWED" in head, "status present in header")
    views = re.findall(r'<figure data-b="(\w+)" data-g="(\w+)">(.*?)</figure>', page, flags=re.S)
    unmarked = [f"{b}-{g}" for b, g, body in views if 'class="band"' not in body or "Shaded: incomplete" not in body]
    record("CON-6 incomplete period marked in every curve view", len(views) == 4 and not unmarked, f"{len(views)} views; unmarked: {unmarked or 'none'}")
    visible_default = re.search(r'id="curve" data-basis="onset" data-grain="daily"', page) is not None
    record("DEG-1 default views set in the markup", visible_default and 'id="map" data-measure="rate"' in page, "curve and map defaults are attributes in the file, not set by script")

    # A7: names
    if a.data:
        import pandas as pd
        files = glob.glob(os.path.join(a.data, "*", "*.xlsx"))
        names = set()
        for f in files:
            book = pd.read_excel(f, sheet_name=None, dtype=object)
            for sheet, cols in {"linelist": ["case_name"], "contacts": ["from", "to"], "serosurvey": ["contact_name", "named_by"]}.items():
                for c in cols:
                    if sheet in book and c in book[sheet]:
                        names.update(str(x).strip() for x in book[sheet][c].dropna())
        names = {x for x in names if len(x) >= 5}
        text = page + "\n" + json.dumps(data, ensure_ascii=False)
        found = [x for x in names if x in text]
        record("A7 no names from the workbook", not found, f"{len(names):,} names from {len(files)} workbooks searched; found {len(found)}")
    else:
        record("A7 no names from the workbook", False, "not run: pass --data")

    width = max(len(c) for c, _, _ in results)
    for cid, ok, detail in results:
        print(f"{'PASS' if ok else 'FAIL'}  {cid.ljust(width)}  {detail}")
    sys.exit(0 if all(ok for _, ok, _ in results) else 1)


if __name__ == "__main__":
    main()
