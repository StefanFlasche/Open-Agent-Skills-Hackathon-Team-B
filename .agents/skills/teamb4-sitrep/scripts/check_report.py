#!/usr/bin/env python3
"""Check a built situation report. Exit code 1 if any check fails.

Usage:

    python3 check_report.py --html sitrep.html --indicators indicators.json \
        --narrative narrative.md --workbook <workbook.xlsx> [--max-kb 2048]

Checks:
  - one file, under the size limit
  - nothing loaded from outside the file, and a content security policy is present
    (a link in a written tab, which the reader may choose to follow, is counted but allowed)
  - every tagged figure in the page matches the indicators file
  - no figure typed by hand in the narrative
  - the cut-off, the status line and the incomplete-period marks are present
  - no name from the workbook appears in the page or the indicators file
    (needs --workbook, pandas and openpyxl)

What it cannot check: whether a sentence is true. "Cases fell" passes if its
figures are placeholders. A person has to read the narrative.

Standard library only, except the names check.
"""
import argparse
import glob
import html
import json
import os
import re
import sys

sys.dont_write_bytecode = True  # leave no __pycache__ in the skill folder
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # this script's own folder, for build_report
from build_report import PLACEHOLDER, Refs, long_date  # noqa: E402

ALLOWED_TYPED = ["100,000"]   # as a rate unit: "per 100,000"
results = []


def record(cid, ok, detail):
    results.append((cid, ok, detail))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--html", required=True)
    ap.add_argument("--indicators", required=True)
    ap.add_argument("--narrative", required=True)
    ap.add_argument("--workbook", help="the workbook, or a folder to search for .xlsx files, for the names check")
    ap.add_argument("--max-kb", type=int, default=2048)
    a = ap.parse_args()
    page = open(a.html, encoding="utf-8").read()
    data = json.load(open(a.indicators, encoding="utf-8"))
    refs = Refs(data)

    # A1
    kb = len(page.encode("utf-8")) / 1024
    record("One file under the size limit", kb <= a.max_kb, f"{kb:.0f} KB (limit {a.max_kb} KB)")

    # A2: anything that could load from outside
    patterns = {
        "address with a scheme or //": r"""(?:src|href|action|poster|data|xlink:href)\s*=\s*["']?\s*(?:[a-z][a-z0-9+.-]*:)?//""",
        "css url() or @import": r"url\(|@import",
        "script network call": r"\bfetch\s*\(|XMLHttpRequest|WebSocket|EventSource|sendBeacon|importScripts|\bimport\s*\(",
        "external element": r"<(?:link|iframe|object|embed|base|audio|video|source)\b|<script[^>]*\bsrc\b",
        "any http(s) address": r"https?://",
    }
    # a link the reader may follow loads nothing; it is allowed in the written tabs only, and counted
    docs = "".join(re.findall(r'<article class="doc">.*?</article>', page, flags=re.S))
    links = re.findall(r'<a href="https?://[^"]*">', docs)
    scan = page
    for link in set(links):
        scan = scan.replace(link, "<a>")
    # a product that keeps its own page (the Dashboard tab) is held as escaped text: decode it, so that it is checked as well
    framed = [json.loads(src) for src in re.findall(r'<script type="application/json" id="tabsrc-[^"]*">(.*?)</script>', page, flags=re.S)]
    scan += "\n".join(framed).replace("http://www.w3.org/", "")  # XML namespace names in drawing code are labels, not addresses
    hits = {k: len(re.findall(p, scan, flags=re.I)) for k, p in patterns.items()}
    record("Nothing loaded from outside", not any(hits.values()), ("; ".join(f"{k}: {v}" for k, v in hits.items() if v) or "no external references")
           + (f"; {len(links)} links for the reader to follow in the written tabs (a person must check each address)" if links else ""))
    record("Content security policy", "Content-Security-Policy" in page and "default-src 'none'" in page, "meta policy with default-src 'none'")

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
    record("Figures match the indicators file", not wrong and len(tagged) > 0, f"{len(tagged)} tagged figures checked" + ("; " + "; ".join(wrong[:5]) if wrong else ""))

    # NAR-3: digits typed in the narrative
    narr = re.sub(r"<!--.*?-->", "", open(a.narrative, encoding="utf-8").read(), flags=re.S)
    placeholders = PLACEHOLDER.findall(narr)
    bare = PLACEHOLDER.sub("", narr)
    for token in ALLOWED_TYPED + [r["age_group"] for r in data["by_age_group"]]:
        bare = bare.replace(token, "")
    # a typed figure is a token with a digit and no letter; names such as H5N12 are left alone
    typed = sorted({m.group(0) for m in re.finditer(r"\S*\d\S*", bare) if not re.search(r"[A-Za-z]", m.group(0))})
    record("No typed figures in the narrative", not typed and len(placeholders) > 0, f"{len(placeholders)} placeholders; typed figures: {typed or 'none'}"
           + (". Dates and ages count as figures: use a placeholder, an age-group label from the brief, or words" if typed else ""))
    body_text = re.sub(r"<(script|style)\b.*?</\1>", "", page, flags=re.S)
    record("No unfilled placeholders in the page", "{{" not in body_text and "}}" not in body_text, "no stray {{ or }}")
    tabs = re.findall(r'<button type="button" role="tab"[^>]*>([^<]*)</button>', page)
    if tabs:
        unfinished = len(re.findall(r'<div class="doc-todo">', page))
        panels = len(re.findall(r'<div class="tabpanel', page))
        record("Every tab has its content", panels == len(tabs), f"{len(tabs)} tabs: {', '.join(html.unescape(t) for t in tabs)}"
               + (f". {unfinished} marked as incomplete previews: say so in your reply" if unfinished else ""))

    # required content
    m = data["meta"]
    head = page[: page.find("<main")]
    record("Cut-off date in the header", long_date(m["cut_off"]) in re.sub(r"<[^>]+>", "", head), long_date(m["cut_off"]))
    record("Review status in the header", "DRAFT FOR REVIEW" in head or "REVIEWED" in head, "status present in header")
    views = re.findall(r'<figure data-b="(\w+)" data-g="(\w+)">(.*?)</figure>', page, flags=re.S)
    unmarked = [f"{b}-{g}" for b, g, body in views if 'class="band"' not in body or "Shaded: incomplete" not in body]
    record("Incomplete period marked in every curve view", len(views) == 4 and not unmarked, f"{len(views)} views; unmarked: {unmarked or 'none'}")
    visible_default = re.search(r'id="curve" data-basis="onset" data-grain="daily"', page) is not None
    has_map = 'id="map"' in page
    record("Default views set in the markup", visible_default and (not has_map or 'id="map" data-measure="rate"' in page),
           "curve and map defaults are attributes in the file, not set by script" if has_map else "curve default set; no map in this report")

    # names
    if a.workbook:
        try:
            import pandas as pd
        except ImportError:
            pd = None
        if os.path.isdir(a.workbook):
            files = sorted(f for f in glob.glob(os.path.join(a.workbook, "**", "*.xlsx"), recursive=True) if not os.path.basename(f).startswith("~$"))
        else:
            files = [a.workbook] if os.path.isfile(a.workbook) else []
        if pd is None:
            record("No names from the workbook", False, "not run: pandas and openpyxl are needed")
        elif not files:
            record("No names from the workbook", False, f"not run: no workbook found at {a.workbook}")
        else:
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
            record("No names from the workbook", not found and len(names) > 0, f"{len(names):,} names from {len(files)} workbook(s) searched; found {len(found)}")
    else:
        record("No names from the workbook", False, "not run: pass --workbook")

    width = max(len(c) for c, _, _ in results)
    for cid, ok, detail in results:
        print(f"{'PASS' if ok else 'FAIL'}  {cid.ljust(width)}  {detail}")
    sys.exit(0 if all(ok for _, ok, _ in results) else 1)


if __name__ == "__main__":
    main()
