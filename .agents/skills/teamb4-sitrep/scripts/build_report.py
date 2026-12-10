#!/usr/bin/env python3
"""Build the situation report as one self-contained HTML file, plus a short text summary.

Usage:

    python3 build_report.py --indicators indicators.json --narrative narrative.md \
        --out sitrep.html [--geo areas.geojson] [--summary-out summary.md] \
        [--title "..."] [--place "..."] [--report-number N] [--issue-date YYYY-MM-DD] \
        [--issuer "..."] [--status draft|reviewed]

Inputs are the indicators file, the narrative and, for the map, the ward boundaries
(GeoJSON with a "ward" property on each feature). This script never opens the
workbook, uses only the Python standard library, reads no clock and makes no
network calls. The same inputs give the same file.

Every {{placeholder}} in the narrative is replaced with a figure from the indicators
file. An unknown placeholder stops the build. Charts and the map are written into
the page as SVG here; the page's own script only switches between views that are
already in the file and turns titles into tooltips.
"""
import argparse
import datetime as dt
import html
import json
import math
import os
import re
import sys
from decimal import ROUND_HALF_UP, Decimal

KNOWN_SCHEMAS = {"0.1"}
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
SMALL_POPULATION = 10000
esc = html.escape


# ---------------------------------------------------------------- formatting

def half_up(x, places=0):
    q = Decimal(1).scaleb(-places)
    return Decimal(str(x)).quantize(q, rounding=ROUND_HALF_UP)


def fmt(value, kind):
    """One place where numbers become text. Percentages: one decimal under 10, whole above."""
    if value is None:
        return "n/a"
    if kind == "int":
        return f"{int(half_up(value)):,}"
    if kind == "pct":
        return f"{half_up(value, 1)}%" if abs(value) < 10 else f"{int(half_up(value))}%"
    if kind == "dec1":
        return f"{half_up(value, 1)}"
    if kind == "dec2":
        return f"{half_up(value, 2)}"
    return str(value)


def d(s):
    return dt.date.fromisoformat(s)


def long_date(s):
    x = d(s)
    return f"{x.day} {MONTHS[x.month - 1]} {x.year}"


def short_date(s):
    x = d(s)
    return f"{x.day} {MONTHS[x.month - 1][:3]}"


def date_range(p):
    a, b = d(p["from"]), d(p["to"])
    if (a.year, a.month) == (b.year, b.month):
        return f"{a.day} to {b.day} {MONTHS[b.month - 1]} {b.year}"
    if a.year == b.year:
        return f"{a.day} {MONTHS[a.month - 1]} to {b.day} {MONTHS[b.month - 1]} {b.year}"
    return f"{long_date(p['from'])} to {long_date(p['to'])}"


def join_words(items):
    items = list(items)
    if not items:
        return "none"
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


# ---------------------------------------------------------------- references

class Refs:
    """Resolve a reference such as C2.previous or ward:Dabel.confirmed to display text."""

    TABLES = {"ward": ("by_ward", "ward"), "zone": ("by_zone", "health_zone"), "age": ("by_age_group", "age_group"),
              "sex": ("by_sex", "sex"), "hospital": ("hospitals", "group")}

    def __init__(self, data):
        self.data = data
        self.meta = data["meta"]
        self.ind = data["indicators"]
        self.tables = {k: {row[key]: row for row in data[name]} for k, (name, key) in self.TABLES.items()}

    @staticmethod
    def col_kind(col):
        return "pct" if col.endswith("_pct") else "int"

    def text(self, ref):
        if ref == "cut_off":
            return long_date(self.meta["cut_off"])
        if ref == "period":
            return date_range(self.meta["period"])
        if ref == "previous_period":
            return date_range(self.meta["previous_period"])
        if ref.startswith("param:"):
            key = ref[6:]
            return fmt(self.meta["parameters"][key], self.col_kind(key))
        if ref.startswith("meta:"):
            return fmt(self.meta[ref[5:]], "int")
        if ":" in ref:
            table, rest = ref.split(":", 1)
            name, col = rest.rsplit(".", 1)
            return fmt(self.tables[table][name][col], self.col_kind(col))
        parts = ref.split(".")
        e = self.ind[parts[0]]
        if len(parts) == 1:
            return fmt(e["value"], e["format"])
        if parts[1] == "change":
            return fmt(abs(e["change_pct"]), "pct")
        if parts[1] == "days":  # the value with its unit, so that 1 reads "1 day"
            t = fmt(e["value"], e["format"])
            return t + (" day" if t == "1" else " days")
        if parts[1] == "trend":  # direction and size together, so the direction is never typed by hand
            c = e["change_pct"]
            return "no change" if abs(c) < 0.5 else ("up " if c > 0 else "down ") + fmt(abs(c), "pct")
        node = e
        for p in parts[1:]:
            node = node[p]
        if isinstance(node, list):
            return join_words(node)
        if isinstance(node, str):
            return node
        if parts[-1] in ("numerator", "denominator", "period_value"):
            return fmt(node, "int")
        return fmt(node, e["format"])

    def span(self, ref):
        try:
            return f'<span data-ref="{esc(ref)}">{esc(self.text(ref))}</span>'
        except Exception as err:  # noqa: BLE001
            sys.exit(f"Unknown placeholder {{{{{ref}}}}} in the narrative ({err!r}). Use only placeholders listed in the data brief "
                     "(data_brief.py). Do not replace it with a typed figure.")


# ---------------------------------------------------------------- narrative

PLACEHOLDER = re.compile(r"\{\{\s*([^{}]+?)\s*\}\}")


def parse_narrative(text):
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    blocks, key = {}, None
    for line in text.splitlines():
        m = re.match(r"^##\s+(\S+)\s*$", line)
        if m:
            key = m.group(1)
            blocks[key] = []
        elif key is not None:
            blocks[key].append(line)
    return {k: "\n".join(v).strip() for k, v in blocks.items()}


def inline(text, refs):
    out = esc(text, quote=False)
    out = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", out)
    return PLACEHOLDER.sub(lambda m: refs.span(m.group(1)), out)


def render_block(text, refs):
    parts = []
    for chunk in re.split(r"\n\s*\n", text):
        lines = [ln for ln in chunk.splitlines() if ln.strip()]
        if not lines:
            continue
        if all(ln.lstrip().startswith("- ") for ln in lines):
            parts.append("<ul>" + "".join(f"<li>{inline(ln.lstrip()[2:], refs)}</li>" for ln in lines) + "</ul>")
        else:
            parts.append(f"<p>{inline(' '.join(ln.strip() for ln in lines), refs)}</p>")
    return "\n".join(parts)


# ---------------------------------------------------------------- SVG charts

def n(x):
    """Compact coordinate."""
    s = f"{x:.1f}"
    return s[:-2] if s.endswith(".0") else s


def nice_axis(vmax, target=4):
    if vmax <= 0:
        return 1, 1
    raw = vmax / target
    mag = 10 ** math.floor(math.log10(raw))
    step = next(m * mag for m in (1, 2, 2.5, 5, 10) if m * mag >= raw)
    top = math.ceil(vmax / step) * step
    return step, top


def bar_chart(stacks, tips, xticks, *, band_from=None, band_text="", marks=(), cap_labels=False, label=""):
    """Stacked columns. stacks: per category, a list of (series class, value), bottom first."""
    W, H, ml, mr, mt, mb = 760, 290, 48, 10, 32, 26
    pw, ph = W - ml - mr, H - mt - mb
    base = mt + ph
    count = len(stacks)
    slot = pw / count
    bw = min(24.0, slot - 2) if slot >= 5 else max(1.0, slot - 1)
    step, top = nice_axis(max(sum(v for _, v in s) for s in stacks))
    o = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="{esc(label)}">']
    if band_from is not None and band_from < count:
        bx = ml + band_from * slot
        o.append(f'<rect class="band" x="{n(bx)}" y="{mt}" width="{n(ml + pw - bx)}" height="{ph}"/>')
        o.append(f'<text x="{W - mr}" y="{mt - 12}" text-anchor="end">{esc(band_text)}</text>')
    ticks = int(round(top / step))
    for i in range(ticks + 1):
        v = i * step
        y = base - ph * v / top
        o.append(f'<line class="{"base" if i == 0 else "grid"}" x1="{ml}" x2="{W - mr}" y1="{n(y)}" y2="{n(y)}"/>')
        o.append(f'<text class="tick" x="{ml - 7}" y="{n(y + 4)}" text-anchor="end">{fmt(v, "int")}</text>')
    for pos, text in marks:
        x = ml + pos * slot
        o.append(f'<line class="mark" x1="{n(x)}" x2="{n(x)}" y1="{mt - 6}" y2="{base}"/>')
        o.append(f'<text x="{n(x + 5)}" y="{mt - 12}">{esc(text)}</text>')
    for i, stack in enumerate(stacks):
        x = ml + i * slot + (slot - bw) / 2
        live = [(c, v) for c, v in stack if v > 0]
        y = base
        for j, (cls, v) in enumerate(live):
            h = ph * v / top
            gap = 2 if j > 0 and h > 3 else 0
            y_bot, y_top = y - gap, y - h
            y = y_top
            hh = max(y_bot - y_top, 0.6)
            if j == len(live) - 1:
                r = min(4.0, bw / 2, hh)
                o.append(f'<path class="s-{cls}" d="M{n(x)},{n(y_bot)}V{n(y_top + r)}Q{n(x)},{n(y_top)} {n(x + r)},{n(y_top)}H{n(x + bw - r)}Q{n(x + bw)},{n(y_top)} {n(x + bw)},{n(y_top + r)}V{n(y_bot)}Z"/>')
            else:
                o.append(f'<rect class="s-{cls}" x="{n(x)}" y="{n(y_top)}" width="{n(bw)}" height="{n(hh)}"/>')
        if cap_labels:
            total = sum(v for _, v in stack)
            o.append(f'<text class="val" x="{n(x + bw / 2)}" y="{n(y - 5)}" text-anchor="middle">{fmt(total, "int")}</text>')
    for pos, text in xticks:
        o.append(f'<text class="tick" x="{n(ml + (pos + 0.5) * slot)}" y="{base + 17}" text-anchor="middle">{esc(text)}</text>')
    for i, tip in enumerate(tips):
        o.append(f'<rect class="hit" x="{n(ml + i * slot)}" y="{mt}" width="{n(slot)}" height="{ph}"><title>{esc(tip)}</title></rect>')
    o.append("</svg>")
    return "".join(o)


def day_tip(row, pairs, note=None):
    x = d(row["date"])
    lines = [f"{DAYS[x.weekday()]} {long_date(row['date'])}"] + [f"{lab}: {fmt(row[k], 'int')}" for lab, k in pairs]
    if note:
        lines.append(note)
    return "\n".join(lines)


def week_tip(row, pairs, note=None):
    end = (d(row["week_start"]) + dt.timedelta(days=row["days_in_extract"] - 1)).isoformat()
    head = f"Week {row['iso_week']}: {date_range({'from': row['week_start'], 'to': end})}"
    lines = [head] + [f"{lab}: {fmt(row[k], 'int')}" for lab, k in pairs]
    if row["partial_week"]:
        lines.append(f"Part week: {row['days_in_extract']} days of data")
    if note:
        lines.append(note)
    return "\n".join(lines)


# ---------------------------------------------------------------- map

MEASURES = [  # key, column, kind, label for the control, unit for the scale
    ("rate", "rate_per_100k", "int", "Confirmed cases per 100,000, cumulative", "per 100,000"),
    ("period", "confirmed_period", "int", "Confirmed cases reported this period", "cases"),
    ("coverage", "coverage_pct", "pct", "Vaccine coverage", "of population"),
    ("investigation", "investigation_rate_pct", "pct", "Alerts investigated", "of alerts"),
]


def classify(values, k=5):
    """Quantile classes; equal values always share a class. Returns class per value and (lo, hi) per class."""
    order = sorted(values)
    breaks = [order[len(order) * i // k] for i in range(1, k)]
    classes = [sum(1 for b in breaks if v >= b) for v in values]
    spans = {}
    for v, c in zip(values, classes):
        lo, hi = spans.get(c, (v, v))
        spans[c] = (min(lo, v), max(hi, v))
    return classes, spans


def ring_centroid(ring):
    a = cx = cy = 0.0
    for (x1, y1), (x2, y2) in zip(ring, ring[1:] + ring[:1]):
        cross = x1 * y2 - x2 * y1
        a += cross
        cx += (x1 + x2) * cross
        cy += (y1 + y2) * cross
    if abs(a) < 1e-12:
        xs, ys = [p[0] for p in ring], [p[1] for p in ring]
        return sum(xs) / len(xs), sum(ys) / len(ys), 0.0
    return cx / (3 * a), cy / (3 * a), abs(a) / 2


def build_map(geo, refs):
    wards = refs.tables["ward"]
    feats = sorted(geo["features"], key=lambda f: f["properties"]["ward"])
    missing = [f["properties"]["ward"] for f in feats if f["properties"]["ward"] not in wards]
    if missing or len(feats) != len(wards):
        sys.exit(f"Ward boundaries and the indicators file do not list the same wards: {missing or 'different counts'}")

    def polys(f):
        g = f["geometry"]
        return g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]

    pts = [p for f in feats for poly in polys(f) for ring in poly for p in ring]
    minx, maxx = min(p[0] for p in pts), max(p[0] for p in pts)
    miny, maxy = min(p[1] for p in pts), max(p[1] for p in pts)
    size, pad = 500.0, 4.0
    s = (size - 2 * pad) / max(maxx - minx, maxy - miny)
    W, H = (maxx - minx) * s + 2 * pad, (maxy - miny) * s + 2 * pad

    def proj(p):
        return (p[0] - minx) * s + pad, (maxy - p[1]) * s + pad

    names = [f["properties"]["ward"] for f in feats]
    cls, scales = {}, []
    for key, col, kind, title, unit in MEASURES:
        classes, spans = classify([wards[w][col] for w in names])
        cls[key] = dict(zip(names, classes))
        items = "".join(
            f'<span><i style="background:var(--seq-{c})"></i>{fmt(lo, kind) if lo == hi else fmt(lo, kind).rstrip("%") + " to " + fmt(hi, kind)}</span>'
            for c, (lo, hi) in sorted(spans.items()))
        scales.append(f'<div class="legend scale" data-m="{key}"><span>{esc(title)}:</span>{items}</div>')

    paths, labels = [], []
    for f in feats:
        w = f["properties"]["ward"]
        row = wards[w]
        dpath, best = [], None
        for poly in polys(f):
            for ring in poly:
                pr = [proj(p) for p in ring]
                dpath.append("M" + "L".join(f"{n(x)},{n(y)}" for x, y in pr) + "Z")
            outer = [proj(p) for p in poly[0]]
            cx, cy, area = ring_centroid(outer)
            xs, ys = [p[0] for p in outer], [p[1] for p in outer]
            if best is None or area > best[2]:
                best = (cx, cy, area, max(xs) - min(xs), max(ys) - min(ys))
        attrs = " ".join(f'data-{key}="{cls[key][w]}"' for key, *_ in MEASURES)
        tip = "\n".join([
            f"{w}, {row['health_zone']} zone",
            f"Population: {fmt(row['population'], 'int')}",
            f"Confirmed cases: {fmt(row['confirmed'], 'int')}",
            f"Per 100,000: {fmt(row['rate_per_100k'], 'int')}",
            f"Reported this period: {fmt(row['confirmed_period'], 'int')}",
            f"Vaccine coverage: {fmt(row['coverage_pct'], 'pct')}",
            f"Alerts investigated: {fmt(row['investigation_rate_pct'], 'pct')}",
        ])
        paths.append(f'<path data-ward="{esc(w)}" {attrs} tabindex="0" role="button" aria-label="{esc(w)}" d="{"".join(dpath)}"><title>{esc(tip)}</title></path>')
        if best[3] > len(w) * 6.1 + 6 and best[4] > 15:
            labels.append(f'<text x="{n(best[0])}" y="{n(best[1] + 3)}" {attrs}>{esc(w)}</text>')
    svg = (f'<svg viewBox="0 0 {n(W)} {n(H)}" role="group" aria-label="Map of wards"><g>{"".join(paths)}</g><g>{"".join(labels)}</g></svg>')
    return svg, "".join(scales)


# ---------------------------------------------------------------- page parts

def definition(refs, iid, label=None):
    e = refs.ind[iid]
    body = [f"<p>{esc(e['definition'])}</p>"] + [f"<p>{esc(c)}</p>" for c in e["caveats"]]
    if "numerator" in e and "denominator" in e:
        body.append(f"<p>{refs.span(iid + '.numerator')} of {refs.span(iid + '.denominator')}.</p>")
    return f'<details class="def"><summary>{esc(label or e["name"])}</summary><div>{"".join(body)}</div></details>'


def change_cell(refs, iid):
    e = refs.ind[iid]
    if "change_pct" not in e:
        return "n/a"
    c = e["change_pct"]
    if abs(c) < 0.5:
        return "&#9644; no change"
    arrow, word = ("&#9650;", "up") if c > 0 else ("&#9660;", "down")
    return f'{arrow} {word} {refs.span(iid + ".change")}'


def headline_table(refs):
    rows = [("Alerts raised", "V1", "V1p"), ("Validated alerts", "V4c", "V4"), ("Confirmed cases", "C1", "C2"),
            ("Suspected, awaiting test", "C3", None), ("Hospital admissions", "S3", "S4"), ("Deaths", "S1", "S2"),
            ("Vaccine doses given", "X1", "X2"), ("Contacts listed", "T1", None)]
    out = ['<div class="scroll"><table class="headline"><thead><tr><th>Indicator</th><th class="n">Cumulative</th><th class="n">This period</th><th class="n">Previous period</th><th>Change</th></tr></thead><tbody>']
    for label, cum, per in rows:
        defs = definition(refs, cum, label)
        if per:
            out.append(f'<tr><td>{defs}</td><td class="n">{refs.span(cum)}</td><td class="n">{refs.span(per)}</td><td class="n">{refs.span(per + ".previous")}</td><td class="chg">{change_cell(refs, per)}</td></tr>')
        else:
            out.append(f'<tr><td>{defs}</td><td class="n">{refs.span(cum)}</td><td class="n"></td><td class="n"></td><td></td></tr>')
    out.append("</tbody></table></div>")
    return "".join(out)


def simple_table(head, rows, numeric_from=1):
    th = "".join(f'<th{" class=n" if i >= numeric_from else ""}>{esc(h)}</th>' for i, h in enumerate(head))
    body = "".join("<tr>" + "".join(f'<td{" class=n" if i >= numeric_from else ""}>{c}</td>' for i, c in enumerate(r)) + "</tr>" for r in rows)
    return f'<div class="scroll"><table><thead><tr>{th}</tr></thead><tbody>{body}</tbody></table></div>'


def table_view(summary, table):
    return f'<details class="tv"><summary>{esc(summary)}</summary>{table}</details>'


def two(narr, key, refs):
    return (f'<div class="two"><div><h3>What the data shows</h3>{render_block(narr[key + ".shows"], refs)}</div>'
            f'<div><h3>What it may mean</h3>{render_block(narr[key + ".means"], refs)}</div></div>')


def build_body(data, narr, geo, refs, place=None):
    m, daily, weekly = data["meta"], data["series"]["daily"], data["series"]["weekly"]
    where = f"{esc(place)}, to" if place else "Data to"
    dates = [r["date"] for r in daily]
    o = []

    # ---- first screen
    o.append('<div class="first">')
    o.append(f'<section id="highlights" class="highlights"><h2>Highlights</h2>{render_block(narr["highlights"], refs)}</section>')
    o.append(f'<section id="headline"><h2>Headline figures</h2>{headline_table(refs)}'
             f'<p class="note">This period: {refs.span("period")}. Previous period: {refs.span("previous_period")}. Select an indicator to see its definition.</p></section>')
    o.append("</div>")

    # ---- time
    mondays = [(i, short_date(x)) for i, x in enumerate(dates) if d(x).weekday() == 0]
    vacc = m["vaccination_start"]
    vacc_day = [(dates.index(vacc) + 0.5, "Vaccination starts")] if vacc in dates else []
    wk_starts = [w["week_start"] for w in weekly]
    vacc_wk = []
    for i, ws in enumerate(wk_starts):
        delta = (d(vacc) - d(ws)).days
        if 0 <= delta < 7:
            vacc_wk = [(i + (delta + 0.5) / 7, "Vaccination starts")]
    onset_band = next((i for i, r in enumerate(daily) if r["onset_provisional"]), None)
    rep_band = next((i for i, r in enumerate(daily) if r["reporting_provisional"]), None)
    onset_band_w = next((i for i, r in enumerate(weekly) if r["onset_provisional"]), None)
    rep_band_w = next((i for i, r in enumerate(weekly) if r["reporting_provisional"]), None)
    onset_txt, rep_txt = "Shaded: incomplete, reports still arriving", "Shaded: incomplete, tests still pending"
    op = [("Confirmed", "confirmed_by_onset"), ("Awaiting test", "suspected_by_onset")]
    rp = [("Confirmed", "confirmed_by_reporting"), ("Awaiting test", "suspected_by_reporting")]

    def stacks(rows, a, b):
        return [[("confirmed", r[a]), ("awaiting", r[b])] for r in rows]

    views = [
        ("onset", "daily", "Confirmed and suspected cases by date of symptom onset, per day",
         bar_chart(stacks(daily, "confirmed_by_onset", "suspected_by_onset"),
                   [day_tip(r, op, "Incomplete: reports still arriving" if r["onset_provisional"] else None) for r in daily],
                   mondays, band_from=onset_band, band_text=onset_txt, marks=vacc_day, label="Epidemic curve by onset date, daily")),
        ("onset", "weekly", "Confirmed and suspected cases by date of symptom onset, per week",
         bar_chart(stacks(weekly, "confirmed_by_onset", "suspected_by_onset"),
                   [week_tip(r, op, "Incomplete: reports still arriving" if r["onset_provisional"] else None) for r in weekly],
                   [(i, short_date(w)) for i, w in enumerate(wk_starts)], band_from=onset_band_w, band_text=onset_txt, marks=vacc_wk, cap_labels=True, label="Epidemic curve by onset date, weekly")),
        ("reporting", "daily", "Confirmed and suspected cases by date of reporting, per day",
         bar_chart(stacks(daily, "confirmed_by_reporting", "suspected_by_reporting"),
                   [day_tip(r, rp, "Incomplete: tests still pending" if r["reporting_provisional"] else None) for r in daily],
                   mondays, band_from=rep_band, band_text=rep_txt, marks=vacc_day, label="Epidemic curve by reporting date, daily")),
        ("reporting", "weekly", "Confirmed and suspected cases by date of reporting, per week",
         bar_chart(stacks(weekly, "confirmed_by_reporting", "suspected_by_reporting"),
                   [week_tip(r, rp, "Incomplete: tests still pending" if r["reporting_provisional"] else None) for r in weekly],
                   [(i, short_date(w)) for i, w in enumerate(wk_starts)], band_from=rep_band_w, band_text=rep_txt, marks=vacc_wk, cap_labels=True, label="Epidemic curve by reporting date, weekly")),
    ]
    o.append('<section id="time"><h2>Epidemiological situation: time</h2>')
    o.append('<div class="curve viz" id="curve" data-basis="onset" data-grain="daily">')
    o.append('<div class="controls js-only">'
             '<fieldset><legend>Date</legend><span class="seg">'
             '<label><input type="radio" name="basis" value="onset" data-target="curve" data-attr="basis" checked>Onset</label>'
             '<label><input type="radio" name="basis" value="reporting" data-target="curve" data-attr="basis">Reporting</label></span></fieldset>'
             '<fieldset><legend>Show</legend><span class="seg">'
             '<label><input type="radio" name="grain" value="daily" data-target="curve" data-attr="grain" checked>Daily</label>'
             '<label><input type="radio" name="grain" value="weekly" data-target="curve" data-attr="grain">Weekly</label></span></fieldset></div>')
    for basis, grain, title, svg in views:
        o.append(f'<figure data-b="{basis}" data-g="{grain}"><figcaption>{esc(title)}</figcaption>'
                 f'<div class="sub">{where} {refs.span("cut_off")}. Weeks start on Monday.</div><div class="plot">{svg}</div></figure>')
    o.append('<div class="legend"><span><i class="k-confirmed"></i>Confirmed</span><span><i class="k-awaiting"></i>Suspected, awaiting test</span>'
             '<span><i class="k-band"></i>Incomplete period</span></div>')
    o.append(f'<p class="caveat">Counts for the shaded days are incomplete and will rise. By onset date, cases from {esc(long_date(m["onset_provisional_from"]))} '
             'onwards have not all been reported yet. By reporting date, the last days still include cases awaiting a test. Neither shows a decline.</p>')
    o.append(table_view("Show the numbers: cases per day", simple_table(
        ["Date", "Confirmed, by onset", "Awaiting test, by onset", "Confirmed, by reporting", "Awaiting test, by reporting"],
        [[esc(long_date(r["date"])), fmt(r["confirmed_by_onset"], "int"), fmt(r["suspected_by_onset"], "int"), fmt(r["confirmed_by_reporting"], "int"), fmt(r["suspected_by_reporting"], "int")] for r in daily])))
    o.append("</div>")

    alerts_svg = bar_chart([[("alerts", r["validated"])] for r in daily], [day_tip(r, [("Validated alerts", "validated"), ("Alerts raised", "alerts"), ("Investigated", "investigated")]) for r in daily],
                           mondays, marks=vacc_day, label="Validated alerts per day")
    o.append('<figure class="viz" style="margin-top:22px"><figcaption>Validated alerts per day</figcaption>'
             '<div class="sub">A different measure from confirmed cases: alerts that passed validation, including illnesses later ruled out by a test. '
             'Counted on the day the alert was raised, so the most recent days are complete.</div>'
             f'<div class="plot">{alerts_svg}</div></figure>')
    o.append(table_view("Show the numbers: alerts per day", simple_table(
        ["Date", "Alerts raised", "Investigated", "Validated"],
        [[esc(long_date(r["date"])), fmt(r["alerts"], "int"), fmt(r["investigated"], "int"), fmt(r["validated"], "int")] for r in daily])))
    o.append(two(narr, "time", refs))
    o.append("</section>")

    # ---- place
    map_svg, scales = build_map(geo, refs) if geo else ("", "")
    wards = sorted(data["by_ward"], key=lambda r: (-r["confirmed"], r["ward"]))
    zones = sorted(r["health_zone"] for r in data["by_zone"])
    cols = [("Ward", "text"), ("Zone", "text"), ("Confirmed", "num"), ("Per 100,000", "num"), ("This period", "num"), ("Deaths", "num"), ("Alerts investigated", "num"), ("Vaccine coverage", "num")]  # headers may wrap
    th = "".join(f'<th data-type="{t}"{" class=n" if t == "num" else ""}{" aria-sort=descending" if h == "Confirmed" else ""}><button type="button">{esc(h)}</button></th>' for h, t in cols)
    trs = []
    small = False
    for r in wards:
        w = r["ward"]
        dagger = ""
        if r["population"] < SMALL_POPULATION:
            dagger, small = " &dagger;", True

        def cell(col, kind="int"):
            return f'<td class="n" data-v="{r[col]}">{refs.span(f"ward:{w}.{col}")}</td>'
        trs.append(f'<tr data-ward="{esc(w)}" data-zone="{esc(r["health_zone"])}"><td data-v="{esc(w)}">{esc(w)}{dagger}</td><td data-v="{esc(r["health_zone"])}">{esc(r["health_zone"])}</td>'
                   + cell("confirmed") + cell("rate_per_100k") + cell("confirmed_period") + cell("deaths") + cell("investigation_rate_pct") + cell("coverage_pct") + "</tr>")
    opts = "".join(f'<option value="{esc(z)}">{esc(z)}</option>' for z in zones)
    measure_opts = "".join(f'<option value="{k}">{esc(t)}</option>' for k, _, _, t, _ in MEASURES)
    per_class = max(1, round(len(wards) / 5))
    if geo:
        o.append('<section id="place"><h2>Epidemiological situation: place</h2><div class="place">')
        o.append(f'<div class="map viz" id="map" data-measure="rate"><figure><figcaption>{"Wards of " + esc(place) if place else "Wards"}</figcaption>'
                 f'<div class="controls js-only"><label>Colour by <select data-target="map" data-attr="measure">{measure_opts}</select></label></div>'
                 f'{map_svg}{scales}<p class="note">Darker means higher. Classes hold about {per_class} wards each. Select a ward to highlight it in the table.</p></figure></div>')
    else:
        o.append('<section id="place"><h2>Epidemiological situation: place</h2><div>'
                 '<p class="note">No ward boundaries were supplied, so there is no map. The ward table holds the same figures.</p>')
    o.append('<div id="annex"><figure><figcaption>Ward table</figcaption>'
             f'<div class="controls js-only"><label>Health zone <select id="zone-filter"><option value="">All zones</option>{opts}</select></label></div>'
             f'<div class="wardbox"><table id="ward-table"><thead><tr>{th}</tr></thead><tbody>{"".join(trs)}</tbody></table></div>'
             + (f'<p class="note">&dagger; Population under {fmt(SMALL_POPULATION, "int")}: rates move a long way on a few cases. Deaths are among confirmed and suspected cases.</p>' if small else "")
             + "</figure></div></div>")
    zrows = [[esc(z["health_zone"])] + [refs.span(f"zone:{z['health_zone']}.{c}") for c in ("population", "confirmed", "rate_per_100k", "confirmed_period", "deaths", "investigation_rate_pct", "coverage_pct")] for z in data["by_zone"]]
    o.append("<h3 style='margin-top:18px'>By health zone</h3>" + simple_table(["Health zone", "Population", "Confirmed", "Per 100,000", "This period", "Deaths", "Alerts investigated", "Vaccine coverage"], zrows))
    o.append(two(narr, "place", refs))
    o.append("</section>")

    # ---- person
    ages = data["by_age_group"]
    top_rate = max(a["rate_per_100k"] or 0 for a in ages)
    rows = []
    for a in ages:
        if a["rate_per_100k"] is None:
            continue
        g = a["age_group"]
        tip = f"Age {g}\nConfirmed cases: {fmt(a['confirmed'], 'int')}\nPopulation: {fmt(a['population'], 'int')}\nPer 100,000: {fmt(a['rate_per_100k'], 'int')}"
        rows.append(f'<div>{esc(g)}</div><div title="{esc(tip)}"><div class="bar" style="width:{n(100 * a["rate_per_100k"] / top_rate)}%"></div></div><div class="v">{refs.span(f"age:{g}.rate_per_100k")}</div>')
    atab = [[esc(a["age_group"]), refs.span(f"age:{a['age_group']}.confirmed"),
             refs.span(f"age:{a['age_group']}.population") if a["population"] else "n/a",
             refs.span(f"age:{a['age_group']}.rate_per_100k") if a["rate_per_100k"] is not None else "n/a",
             refs.span(f"age:{a['age_group']}.admitted"),
             refs.span(f"age:{a['age_group']}.admitted_pct") if a["admitted_pct"] is not None else "n/a",
             refs.span(f"age:{a['age_group']}.deaths")] for a in ages]
    o.append('<section id="person"><h2>Epidemiological situation: person</h2>'
             '<figure class="viz"><figcaption>Confirmed cases per 100,000 population, by age group</figcaption>'
             f'<div class="sub">Cumulative to {refs.span("cut_off")}. Cases with no age recorded are left out of rates.</div><div class="rows">{"".join(rows)}</div></figure>'
             + simple_table(["Age group", "Confirmed", "Population", "Per 100,000", "Admitted", "Share admitted", "Deaths"], atab)
             + '<p class="note">Deaths here are among confirmed cases. Age by sex is shown for the city only, never by ward.</p>'
             + two(narr, "person", refs) + "</section>")

    # ---- severity
    rows = []
    for h in data["hospitals"]:
        g = h["group"]
        if h["use_pct"] is None:
            continue
        over = " &#9650; over capacity" if h["use_pct"] > 100 else ""
        tip = f"{g}\nEstimated patients: {fmt(h['estimated_patients'], 'int')}\nOutbreak beds: {fmt(h['beds'], 'int')}\nEstimated use: {fmt(h['use_pct'], 'pct')}"
        rows.append(f'<div>{esc(g)}</div><div class="track" title="{esc(tip)}"><div style="width:{n(min(100, h["use_pct"]))}%"></div></div>'
                    f'<div class="v">{refs.span(f"hospital:{g}.estimated_patients")} of {refs.span(f"hospital:{g}.beds")} beds, {refs.span(f"hospital:{g}.use_pct")}{over}</div>')
    sev = [["Deaths, confirmed and suspected", refs.span("S1"), refs.span("S2"), refs.span("S2.previous")],
           ["Hospital admissions, confirmed and suspected", refs.span("S3"), refs.span("S4"), refs.span("S4.previous")]]
    o.append('<section id="severity"><h2>Severity and hospital capacity</h2>'
             + simple_table(["", "Cumulative", "This period", "Previous period"], sev)
             + '<figure class="viz" style="margin-top:16px"><figcaption>Estimated patients in hospital against outbreak beds</figcaption>'
             f'<div class="sub">Estimated from the line list, not measured. {esc(refs.ind["S8"]["caveats"][0])}</div><div class="rows">{"".join(rows)}</div></figure>'
             + two(narr, "severity", refs) + "</section>")

    # ---- surveillance
    frows = [[esc(f["stage"]), fmt(f["cumulative"], "int"), fmt(f["period"], "int")] for f in data["funnel"]]
    prow = [[esc(f"{short_date(w['week_start'])}" + (" (part week)" if w["partial_week"] else "")), fmt(w["confirmed_by_reporting"] + w["ruled_out_by_reporting"], "int"),
             fmt(w["confirmed_by_reporting"], "int"), fmt(w["positivity_by_reporting_pct"], "pct")] for w in weekly]
    below = [r for r in sorted(data["by_ward"], key=lambda r: r["investigation_rate_pct"]) if r["investigation_rate_pct"] < m["parameters"]["investigation_target_pct"]]
    below_txt = ", ".join(f'{esc(r["ward"])} ({refs.span("ward:" + r["ward"] + ".investigation_rate_pct")})' for r in below)
    o.append('<section id="surveillance"><h2>Surveillance and laboratory</h2><div class="two" style="margin-top:0">'
             '<figure><figcaption>From alert to confirmed case</figcaption>' + simple_table(["Stage", "Cumulative", "This period"], frows) + "</figure>"
             '<figure><figcaption>Tests and positivity by week of reporting</figcaption>' + simple_table(["Week starting", "Tested", "Confirmed", "Positive"], prow) + "</figure></div>"
             f'<p class="note" style="margin-top:10px">Wards investigating under {refs.span("param:investigation_target_pct")} of alerts, lowest first: {below_txt}.</p>'
             + two(narr, "surveillance", refs) + "</section>")

    # ---- vaccination, contacts, outlook, actions
    vrows = [[esc(z["health_zone"])] + [refs.span(f"zone:{z['health_zone']}.{c}") for c in ("population", "doses", "coverage_pct", "rate_per_100k")] for z in data["by_zone"]]
    o.append('<section id="vaccination"><h2>Response: vaccination</h2>'
             + simple_table(["Health zone", "Population", "Doses given", "Coverage", "Confirmed cases per 100,000"], vrows)
             + f'<p class="note">{esc(refs.ind["X3"]["caveats"][0])}</p>' + two(narr, "vaccination", refs) + "</section>")
    labels = {"case": "Became a case", "lost_to_followup": "Lost to follow-up", "under_followup": "Under follow-up in the register", "unknown": "Status unknown"}
    crows = [[esc(labels.get(c["status"], c["status"])), fmt(c["contacts"], "int")] for c in data["contacts_by_status"]]
    o.append('<section id="contacts"><h2>Response: contact tracing</h2>' + simple_table(["Status in the register", "Contacts"], crows)
             + f'<p class="note">{esc(refs.ind["T3"]["caveats"][0])}</p>' + two(narr, "contacts", refs) + "</section>")
    o.append(f'<section id="outlook"><h2>Transmission and outlook</h2>{render_block(narr["outlook"], refs)}</section>')
    o.append(f'<section id="actions"><h2>Gaps, risks and suggested actions</h2><p class="note">Suggestions for the incident team to consider, not instructions.</p>{render_block(narr["actions"], refs)}</section>')

    # ---- data notes
    c = m["completeness_pct"]
    notes = [
        f'Source: {esc(m["source_file"])}. Data to the end of {refs.span("cut_off")}.',
        f'{refs.span("meta:rows_read")} line-list rows were read. {refs.span("meta:duplicate_rows_removed")} duplicate rows were removed, leaving {refs.span("meta:records_after_deduplication")} records. '
        'Rows were treated as the same record when they agreed on every field that both had filled in.',
        f'Fields recorded: onset date {fmt(c["date_onset"], "pct")}, reporting date {fmt(c["date_reporting"], "pct")}, age {fmt(c["age"], "pct")}, sex {fmt(c["sex"], "pct")} of records.',
        f'Incomplete: onset-date counts from {esc(long_date(m["onset_provisional_from"]))}; reporting-date counts from {esc(long_date(m["reporting_provisional_from"]))}, while tests are pending.',
        "Not assessed: vaccine effectiveness, reproduction number, projections. Fatality figures are descriptive only.",
        "No names, record identifiers or individual records are included in this file.",
    ]
    review = ["The headline figures, against the indicators file and any totals already published.", "The trend statement in the highlights.",
              "The hospital capacity estimate, against bed returns.", "Every suggested action.", "That nothing identifies an individual, especially in small wards."]
    o.append('<section id="notes"><h2>Data notes and limitations</h2><ul>' + "".join(f"<li>{x}</li>" for x in notes) + "</ul>"
             '<h3 style="margin-top:14px">A person must check before release</h3><ul>' + "".join(f"<li>{esc(x)}</li>" for x in review) + "</ul></section>")
    return "\n".join(o)


def build(data, narrative_text, geo, template, opts):
    if data["meta"].get("schema_version") not in KNOWN_SCHEMAS:
        sys.exit(f"Unknown indicators schema version: {data['meta'].get('schema_version')!r}")
    refs = Refs(data)
    narr = parse_narrative(narrative_text)
    needed = ["highlights", "outlook", "actions"] + [f"{k}.{s}" for k in ("time", "place", "person", "severity", "surveillance", "vaccination", "contacts") for s in ("shows", "means")]
    missing = [k for k in needed if not narr.get(k)]
    if missing:
        sys.exit(f"Narrative blocks missing: {', '.join(missing)}")
    m = data["meta"]
    meta_line = [f'<span>Data to <strong>{refs.span("cut_off")}</strong></span>',
                 f'<span>Reporting period <strong>{refs.span("period")}</strong>, compared with {refs.span("previous_period")}</span>']
    issue = []
    if opts.report_number:
        issue.append(f"Report No. {esc(str(opts.report_number))}")
    if opts.issue_date:
        issue.append(f"issued {esc(long_date(opts.issue_date))}")
    if issue:
        meta_line.append(f"<span>{', '.join(issue)}</span>")
    if opts.issuer:
        meta_line.append(f"<span>{esc(opts.issuer)}</span>")
    if opts.status == "draft":
        status = "<strong>DRAFT FOR REVIEW</strong> &middot; Generated with AI assistance. Not yet checked by a person."
    else:
        status = "<strong>REVIEWED</strong> &middot; Generated with AI assistance and checked by a person."
    footer = (f'Built from {esc(m["source_file"])} &middot; data to {esc(long_date(m["cut_off"]))} &middot; {fmt(m["duplicate_rows_removed"], "int")} duplicate rows removed &middot; '
              f'indicators schema {esc(m["schema_version"])} &middot; period {m["parameters"]["period_days"]} days. This file is self-contained and loads nothing from the internet.')
    slots = {"title": esc(opts.title), "header_meta": "".join(meta_line), "status": status, "body": build_body(data, narr, geo, refs, opts.place), "footer": footer}
    page = re.sub(r"<!--@(\w+)-->", lambda mm: slots[mm.group(1)], template)
    visible = re.sub(r"<(script|style)\b.*?</\1>", "", page, flags=re.S)
    stray = re.search(r"\{\{|\}\}", visible)
    if stray:
        near = re.sub(r"<[^>]+>", " ", visible[max(0, stray.start() - 80): stray.start() + 40])
        sys.exit("A placeholder in the narrative is not closed properly. Found a stray '{{' or '}}' near: ..." + " ".join(near.split()) + "...")
    return page, summary_md(data, narr, refs, opts)


def summary_md(data, narr, refs, opts):
    strip = lambda s: re.sub(r"<[^>]+>", "", s)  # noqa: E731
    lines = [f"# {opts.title}", "", f"Data to {refs.text('cut_off')}. Period {refs.text('period')}, compared with {refs.text('previous_period')}.",
             "DRAFT FOR REVIEW. Generated with AI assistance." if opts.status == "draft" else "Reviewed.", "", "## Highlights", ""]
    for ln in narr["highlights"].splitlines():
        if ln.strip().startswith("- "):
            lines.append("- " + html.unescape(strip(inline(ln.strip()[2:], refs).replace("<strong>", "**").replace("</strong>", "**"))))
    lines += ["", "## Headline figures", "", "| Indicator | Cumulative | This period | Previous period |", "|---|---|---|---|"]
    for label, cum, per in [("Alerts raised", "V1", "V1p"), ("Validated alerts", "V4c", "V4"), ("Confirmed cases", "C1", "C2"), ("Suspected, awaiting test", "C3", None),
                            ("Hospital admissions", "S3", "S4"), ("Deaths", "S1", "S2"), ("Vaccine doses given", "X1", "X2"), ("Contacts listed", "T1", None)]:
        lines.append(f"| {label} | {refs.text(cum)} | {refs.text(per) if per else ''} | {refs.text(per + '.previous') if per else ''} |")
    lines += ["", "The most recent onset-date figures are incomplete and do not show a decline. Full report: the HTML file alongside this summary.", ""]
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--indicators", required=True)
    ap.add_argument("--narrative", required=True)
    ap.add_argument("--geo", help="ward boundaries (GeoJSON, 'ward' property); without it the report has no map")
    ap.add_argument("--out", required=True)
    ap.add_argument("--template", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), os.pardir, "assets", "report-template.html"))
    ap.add_argument("--summary-out")
    ap.add_argument("--title", default="Situation Report")
    ap.add_argument("--place", help="name of the place, for chart and map captions")
    ap.add_argument("--report-number")
    ap.add_argument("--issue-date")
    ap.add_argument("--issuer")
    ap.add_argument("--status", choices=["draft", "reviewed"], default="draft")
    ap.add_argument("--workdir", help="work folder of the other products: each one found in its report/ folder becomes a tab of this page")
    a = ap.parse_args()

    def read(path):
        with open(path, encoding="utf-8") as f:
            return f.read()
    if a.issue_date:
        try:
            d(a.issue_date)
        except ValueError:
            sys.exit(f"--issue-date must be YYYY-MM-DD, got {a.issue_date!r}")
    geo = json.loads(read(a.geo)) if a.geo else None
    if geo is not None:
        feats = geo.get("features") or []
        if not feats or any("ward" not in (f.get("properties") or {}) for f in feats):
            sys.exit(f"{a.geo} is not a ward boundary file: every feature needs a 'ward' property. "
                     "Pass the file with one feature per ward (not health zones), or leave --geo out to build without a map.")
    data = json.loads(read(a.indicators))
    page, summary = build(data, read(a.narrative), geo, read(a.template), a)
    if a.workdir:
        sys.dont_write_bytecode = True  # leave no __pycache__ in the skill folder
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        from unified import add_tabs  # the other products, as tabs of the same page
        page = add_tabs(page, a.workdir, data)
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(a.out, "w", encoding="utf-8", newline="\n") as f:
        f.write(page)
    print(f"Wrote {a.out} ({len(page.encode('utf-8')) / 1024:.0f} KB)")
    if a.summary_out:
        with open(a.summary_out, "w", encoding="utf-8", newline="\n") as f:
            f.write(summary)
        print(f"Wrote {a.summary_out}")


if __name__ == "__main__":
    main()
