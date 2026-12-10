#!/usr/bin/env python3
"""Put every report product into one page, as tabs at the top.

Used by build_report.py when it is given --workdir. Not run by itself.

The situation report is the first tab and stays in the page as built. Each other
product found in WORKDIR/report/ becomes a further tab:

    dashboard.html   the interactive dashboard (build_interactive.py)
    sitrep.md        the external situation report in the fixed format
    don.md           Disease Outbreak News
    rra.md           rapid risk assessment
    eis.md           EIS event posting

The Markdown products are converted here, in the same style as the situation
report. The dashboard keeps its own page and scripts, held inside this file and
opened in a frame when its tab is first chosen. Nothing is loaded from outside.

Before anything is written, the figures that the situation report and the work
folder both hold are compared. The build stops if they differ, because two tabs
of one page must not give two values for the same figure.

Standard library only.
"""
import html
import json
import os
import re
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from md_to_html import convert  # noqa: E402

ASSETS = os.path.join(HERE, os.pardir, "assets")
DRAFT = "<strong>DRAFT FOR REVIEW</strong> &middot; Generated with AI assistance. Not yet checked or cleared by a person."
# key, tab label, file in WORKDIR/report, status line shown above the document (and printed with it)
PRODUCTS = [
    ("dashboard", "Dashboard", "dashboard.html", None),
    ("external", "External situation report", "sitrep.md", DRAFT),
    ("don", "Disease Outbreak News", "don.md", DRAFT + " A Disease Outbreak News needs clearance by the responsible WHO team before release."),
    ("rra", "Rapid risk assessment", "rra.md", DRAFT + " Every risk level needs agreement by the assessors."),
    ("eis", "EIS posting", "eis.md", "<strong>RESTRICTED: for National IHR Focal Points.</strong> " + DRAFT),
]
# situation report indicator -> (path in the work folder's indicators.json, decimals compared)
SHARED = {
    "C1": ("counts.cases", 0), "C2": ("counts.cases_period", 0), "C3": ("counts.suspected", 0), "C4": ("counts.not_a_case", 0),
    "C5": ("counts.incidence_per_100k", 0), "C9": ("growth.doubling_days", 1),
    "S1": ("severity.deaths", 0), "S2": ("severity.deaths_period", 0), "S3": ("severity.admissions", 0), "S4": ("severity.admissions_period", 0),
    "S5": ("severity.share_cases_admitted", 1), "S6": ("severity.cfr_all_cases", 1), "S7": ("severity.cfr_resolved", 1),
    "S8": ("severity.estimated_in_hospital", 0), "S9": ("severity.estimated_bed_use_pct", 1),
    "X1": ("vaccination.doses", 0), "X2": ("vaccination.doses_period", 0), "X3": ("vaccination.coverage_pct", 1), "X6": ("vaccination.days_to_full_coverage", 0),
    "T1": ("contacts.listed", 0), "T2": ("contacts.per_case", 2), "T3": ("contacts.active", 0), "T4": ("contacts.lost_pct", 1),
    "K1": ("serosurvey.positive_pct", 1), "K2": ("serosurvey.never_notified_pct", 1),
}


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def dig(obj, path):
    for key in path.split("."):
        if not isinstance(obj, dict) or obj.get(key) is None:
            return None
        obj = obj[key]
    return obj


def compare(data, work):
    """Figures held by both indicator files. Returns (number compared, list of differences)."""
    diffs, n = [], 0

    def same(label, mine, theirs, dec=0):
        nonlocal n
        if mine is None or theirs is None:
            return
        n += 1
        if isinstance(mine, (int, float)) and isinstance(theirs, (int, float)):
            ok = abs(round(float(mine), dec) - round(float(theirs), dec)) < 10 ** -(dec + 2)
        else:
            ok = str(mine) == str(theirs)
        if not ok:
            diffs.append(f"{label}: situation report {mine}, work folder {theirs}")
    m, w = data["meta"], work.get("meta", {})
    same("cut-off date", m["cut_off"], w.get("cutoff"))
    same("days of onset counts treated as incomplete", m["parameters"]["provisional_onset_days"], w.get("incomplete_days") or None)
    for ref, (path, dec) in SHARED.items():
        e = data["indicators"].get(ref)
        if e is not None:
            same(f"{e['name']} ({ref}, {path})", e.get("value"), dig(work, path), dec)
    return n, diffs


def document(key, status, md_path):
    """One Markdown product as a panel body. Returns (html, list of things still missing)."""
    md = read(md_path)
    todo = []
    for t in re.findall(r"\[MISSING:\s*([^\]]*)\]", md):
        t = " ".join(t.split())
        t = re.sub(r"^set\.(\w+)$", lambda mm: mm.group(1).replace("_", " ") + " (not given)", t)  # a value the user did not supply
        if t not in todo:
            todo.append(t)
    unwritten = len(re.findall(r"<!-- WRITE:", md))
    body = convert(md, os.path.dirname(os.path.abspath(md_path)))
    body = re.sub(r"\bid='", f"id='{key}-", body)
    body = re.sub(r"\[MISSING:[^\]]*\]", lambda mm: f'<mark class="missing">{mm.group(0)}</mark>', body)
    note = ""
    if todo or unwritten:
        items = ([f"{unwritten} section{'s' if unwritten != 1 else ''} not written yet"] if unwritten else []) + [html.escape(t) for t in todo]
        note = ('<div class="doc-todo"><strong>Incomplete: a preview, not a draft that can be released.</strong> Still to be supplied or written:<ul>'
                + "".join(f"<li>{i}</li>" for i in items) + "</ul></div>")
        todo = todo + ([f"{unwritten} sections not written"] if unwritten else [])
    return f'<div class="doc-wrap"><div class="doc-status">{status}</div>{note}<article class="doc">{body}</article></div>', todo


def add_tabs(page, workdir, data, log=print):
    """Return the situation report page with a tab for each product found in workdir/report."""
    ind = os.path.join(workdir, "indicators", "indicators.json")
    if os.path.exists(ind):
        n, diffs = compare(data, json.loads(read(ind)))
        if diffs:
            sys.exit("The situation report and the work folder give different values for the same figure:\n  " + "\n  ".join(diffs)
                     + "\nRun epi_indicators.py again with --align-with <the indicators.json from compute_indicators.py>, rebuild the products "
                       "in the work folder, then build again. Do not edit either file by hand.")
        log(f"{n} figures in the two indicator files agree")
    dash = os.path.join(workdir, "report", "dashboard.html")
    if os.path.exists(dash):  # the dashboard holds its own copy of the data: it must have been built after the indicators were aligned
        text = read(dash)
        held = {k: (re.search(pat, text) or [None, None])[1] for k, pat in
                {"cutoff": r'"cutoff":"([\d-]+)"', "incomplete": r'"incompleteDays":(\d+)', "doubling": r'"doubling":([\d.]+)'}.items()}
        c9 = data["indicators"].get("C9", {}).get("value")
        want = {"cutoff": data["meta"]["cut_off"], "incomplete": str(data["meta"]["parameters"]["provisional_onset_days"]), "doubling": None if c9 is None else str(c9)}
        stale = [f"{k}: situation report {want[k]}, dashboard {held[k]}" for k in want if want[k] is not None and held[k] is not None
                 and (float(want[k]) != float(held[k]) if k != "cutoff" else want[k] != held[k])]
        if stale:
            sys.exit("The dashboard was built from different figures than the situation report:\n  " + "\n  ".join(stale)
                     + "\nRun build_interactive.py again (SKILL.md step 4), then build again.")
    tabs = [("sitrep", "Situation report")]
    panels = []
    for key, label, name, status in PRODUCTS:
        path = os.path.join(workdir, "report", name)
        if not os.path.exists(path):
            continue
        if name.endswith(".html"):
            src = json.dumps(read(path), ensure_ascii=False).replace("<", "\\u003c")
            inner = (f'<script type="application/json" id="tabsrc-{key}">{src}</script>'
                     '<noscript><p class="doc-wrap">This tab needs JavaScript. The other tabs follow below.</p></noscript>')
            cls = "tabpanel frame-panel"
        else:
            inner, todo = document(key, status, path)
            cls = "tabpanel"
            if todo:
                log(f"{label}: incomplete, shown as a marked preview. Still needed: " + "; ".join(todo))
        tabs.append((key, label))
        panels.append(f'<div class="{cls}" id="tab-{key}" data-tab="{key}" role="tabpanel" aria-label="{html.escape(label)}">{inner}</div>')
    if not panels:
        log(f"No other products found in {os.path.join(workdir, 'report')}: the report is built without tabs")
        return page
    bar = ('<div class="tabbar" role="tablist" aria-label="Report products">'
           + "".join(f'<button type="button" role="tab" id="tabbtn-{k}" data-tab="{k}" aria-controls="tab-{k}" aria-selected="{"true" if i == 0 else "false"}">{html.escape(lab)}</button>'
                     for i, (k, lab) in enumerate(tabs))
           + '<button type="button" class="tab-print">Print this tab</button></div>')
    for marker in ("<body>", '<div id="tip"', "</head>", "</body>"):
        if page.count(marker) != 1:
            sys.exit(f"Cannot add tabs: expected one '{marker}' in the report page, found {page.count(marker)}")
    page = page.replace("</head>", f"<style>\n{read(os.path.join(ASSETS, 'tabs.css'))}</style>\n</head>")
    page = page.replace("<body>", f'<body>\n{bar}\n<div class="tabpanel" id="tab-sitrep" data-tab="sitrep" role="tabpanel" aria-label="Situation report">')
    page = page.replace('<div id="tip"', "</div>\n" + "\n".join(panels) + '\n<div id="tip"')
    page = page.replace("</body>", f"<script>\n{read(os.path.join(ASSETS, 'tabs.js'))}</script>\n</body>")
    log("Tabs: " + ", ".join(lab for _, lab in tabs))
    return page
