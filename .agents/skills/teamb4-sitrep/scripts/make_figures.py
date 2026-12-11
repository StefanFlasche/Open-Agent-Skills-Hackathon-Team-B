#!/usr/bin/env python3
"""Draw the standard outbreak figures from indicators.json.

Usage:
    python make_figures.py --workdir WORKDIR [--only epicurve,map,...] [--dpi 200]
                           [--annotate "2026-03-24=Vaccination starts"]

Reads WORKDIR/indicators/indicators.json (from epi-indicators) and the boundary
file named in it. Writes PNGs to WORKDIR/figures/ and figures.json with a title,
caption and alt text for each, which report writers paste with the figure.
Figures whose data is missing are skipped. Needs matplotlib.
"""
import argparse
import json
import os
from datetime import date, timedelta

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Patch
import numpy as np

BLUE, LIGHT, ORANGE, AQUA, VIOLET = "#257de0", "#9dc8f7", "#f47230", "#00b894", "#6a4ce2"
CRIT, SERIOUS = "#dc3c3d", "#f18a59"
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"
SEQ = ["#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"]
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.edgecolor": INK2, "axes.labelcolor": INK2,
                     "xtick.color": INK2, "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "axes.grid.axis": "y", "grid.color": GRID, "grid.linewidth": .8, "axes.axisbelow": True})


def fmt(n):
    return f"{n:,.0f}"


def dlab(d):
    return f"{d.day} {d.strftime('%b')}"


def total(ind, key):
    s = ind["series"].get(key)
    if not s:
        return None
    return np.array([sum(v[i] for v in s.values()) for i in range(len(ind["days"]))])


def date_axis(ax, days, step=None):
    n = len(days)
    step = step or max(7, 7 * round(n / 7 / 8))
    idx = list(range(0, n, step))
    ax.set_xticks(idx)
    ax.set_xticklabels([dlab(days[i]) for i in idx])
    ax.set_xlim(-0.6, n - 0.4)


def place_title(ind):
    m = ind["meta"]
    return f"{m.get('place') or ''}{', ' if m.get('place') else ''}data to {m['cutoff']}"


def epicurve(ind, out, annotations):
    on, su = total(ind, "cases_onset"), total(ind, "susp_onset")
    if on is None:
        return None
    days = [date.fromisoformat(d) for d in ind["days"]]
    m = ind["meta"]; inc = m["incomplete_days"]; n = len(days)
    fig, ax = plt.subplots(figsize=(9, 3.6))
    ax.bar(range(n), on, width=.85, color=BLUE, label=f"{m['case_label'].capitalize()} cases")
    if su is not None and su.sum():
        ax.bar(range(n), su, bottom=on, width=.85, color=LIGHT, label="Suspected (awaiting test)")
    ax.set_ylim(0, ax.get_ylim()[1] * 1.22)
    if inc:
        ax.axvspan(n - inc - .5, n - .5, color="#888", alpha=.13, lw=0)
        ax.text(n - .7, ax.get_ylim()[1] * .97, f"Last {inc} days incomplete\n(reporting delay)", ha="right", va="top", color=INK2, fontsize=8)
    for d, lab in annotations:
        i = (d - days[0]).days
        if 0 <= i < n:
            ax.axvline(i - .5, color=INK2, ls=(0, (3, 3)), lw=1)
            ax.text(i, ax.get_ylim()[1] * .9, lab, color=INK, fontsize=8)
    date_axis(ax, days)
    ax.set_ylabel("Cases per day")
    ax.legend(frameon=False, loc="upper left")
    ax.set_title(f"Cases by date of symptom onset, {place_title(ind)}", loc="left", color=INK, fontsize=10)
    fig.tight_layout(); fig.savefig(out); plt.close(fig)
    no_onset = ind["counts"]["cases"] - int(on.sum())
    return {"title": "Epidemic curve by date of onset",
            "caption": f"Cases by date of symptom onset. The last {inc} days are shaded: cases with recent onset are mostly not yet reported, so the fall there is not a decline. {fmt(no_onset)} cases with no onset date are not shown.",
            "alt": f"Bar chart of daily cases by onset date from {dlab(days[0])} to {dlab(days[-1])}, peaking at {fmt(on[:n - inc].max() if inc else on.max())} a day before the incomplete period."}


def trend(ind, out):
    rep, val = total(ind, "cases_report"), total(ind, "validated")
    days = [date.fromisoformat(d) for d in ind["days"]]
    n = len(days); w = min(n, 42)
    panels = [("Cases by reporting date", rep, BLUE)] + ([("Validated alerts", val, ORANGE)] if val is not None else [])
    fig, axs = plt.subplots(1, len(panels), figsize=(9, 3), squeeze=False)
    for ax, (t, y, c) in zip(axs[0], panels):
        ax.bar(range(w), y[-w:], width=.85, color=c)
        date_axis(ax, days[-w:], 7)
        ax.set_title(t, loc="left", color=INK, fontsize=10)
    fig.suptitle(f"Last {w} days, {place_title(ind)}", x=.01, ha="left", color=INK2, fontsize=9)
    fig.tight_layout(); fig.savefig(out); plt.close(fig)
    c = ind["counts"]
    return {"title": "Recent trend (not affected by onset-to-report delay)",
            "caption": f"Daily cases by reporting date{' and validated alerts' if val is not None else ''} over the last {w} days. Cases reported: {fmt(c['cases_period'])} in the latest period against {fmt(c['cases_prev'])} the period before.",
            "alt": f"{len(panels)} bar charts of daily counts over the last {w} days."}


def choropleth(ind, workdir, out):
    b = ind["meta"].get("boundaries")
    if not b:
        return None
    gj = json.load(open(os.path.join(workdir, "clean", b["file"]), encoding="utf-8"))
    rows = {r["area2"]: r for r in ind["areas"]}
    use_rate = all(r.get("rate") is not None for r in rows.values())
    val = {k: (r["rate"] if use_rate else r["cases"]) for k, r in rows.items()}
    qs = sorted(val.values())
    brk = [qs[int(len(qs) * i / 5)] for i in range(1, 5)]
    col = lambda v: SEQ[[i for i, x in enumerate(brk + [float("inf")]) if v < x][0] + 1] if v > 0 else "#f0f0f0"
    fig, ax = plt.subplots(figsize=(6.5, 6))
    cents = []
    for f in gj["features"]:
        nm = f["properties"][b["area2_field"]]
        g = f["geometry"]; polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
        v = val.get(nm, 0)
        for p in polys:
            ax.add_patch(Polygon(p[0], closed=True, fc=col(v), ec="white", lw=.8))
        xy = np.array(polys[0][0]); cents.append((v, nm, xy[:, 0].mean(), xy[:, 1].mean()))
    labelled = [c for c in sorted(cents, reverse=True) if not rows.get(c[1], {}).get("small_population")][:5]
    for v, nm, x, y in labelled:
        ax.text(x, y, nm, ha="center", va="center", fontsize=8, color=INK, fontweight="bold",
                path_effects=[__import__("matplotlib.patheffects", fromlist=["x"]).withStroke(linewidth=2.5, foreground="white")])
    ax.autoscale_view(); ax.set_aspect("equal"); ax.axis("off")
    edges = [qs[0]] + brk + [qs[-1]]
    ax.legend(handles=[Patch(fc=SEQ[i + 1], label=f"{fmt(edges[i])}–{fmt(edges[i + 1])}") for i in range(5)], frameon=False,
              loc="lower left", bbox_to_anchor=(1, 0), title="Cases per 100,000" if use_rate else "Cases")
    lab = ind["meta"]["labels"]["area2"]
    ax.set_title(f"{'Cumulative incidence' if use_rate else 'Cases'} by {lab.lower()}, {place_title(ind)}", loc="left", color=INK, fontsize=10)
    fig.tight_layout(); fig.savefig(out, bbox_inches="tight"); plt.close(fig)
    top = sorted(cents, reverse=True)[:3]
    return {"title": f"Map: {'incidence' if use_rate else 'cases'} by {lab.lower()}",
            "caption": f"{'Cases per 100,000 population' if use_rate else 'Cases'} by {lab.lower()}, in five classes of equal size. The five highest with at least {ind['meta']['small_pop']:,} residents are labelled; rates in smaller populations are unstable.",
            "alt": f"Map of {len(cents)} {lab.lower()}s shaded by {'rate' if use_rate else 'cases'}; highest: " + ", ".join(f"{nm} ({fmt(v)})" for v, nm, _, _ in top) + "."}


def area_bars(ind, out):
    rows = sorted(ind["areas"], key=lambda r: -r["cases"])[:15]
    lab = ind["meta"]["labels"]["area2"]
    fig, ax = plt.subplots(figsize=(6.5, .32 * len(rows) + 1))
    y = np.arange(len(rows))[::-1]
    ax.barh(y, [r["cases"] for r in rows], color=BLUE, height=.7)
    ax.barh(y, [r["cases_period"] for r in rows], color=ORANGE, height=.35, label=f"Reported in the last {ind['meta']['period_days']} days")
    for yi, r in zip(y, rows):
        rate = f"  {fmt(r['rate'])}/100k" + (" †" if r.get("small_population") else "") if r.get("rate") is not None else ""
        ax.text(r["cases"], yi, f" {fmt(r['cases'])}{rate}", va="center", fontsize=8, color=INK2)
    ax.set_yticks(y); ax.set_yticklabels([r["area2"] for r in rows]); ax.grid(axis="x", color=GRID); ax.grid(axis="y", visible=False)
    ax.legend(frameon=False, loc="lower right")
    ax.set_title(f"Cases by {lab.lower()} (top {len(rows)}), {place_title(ind)}", loc="left", color=INK, fontsize=10)
    ax.set_xlim(0, max(r["cases"] for r in rows) * 1.35)
    fig.tight_layout(); fig.savefig(out); plt.close(fig)
    return {"title": f"Cases by {lab.lower()}", "caption": f"Cumulative cases (long bars) and cases reported in the latest period (short bars); rate per 100,000 shown where population is known. † population under {ind['meta']['small_pop']:,}.",
            "alt": f"Horizontal bars for the {len(rows)} {lab.lower()}s with most cases; highest {rows[0]['area2']} with {fmt(rows[0]['cases'])}."}


def age_sex(ind, out):
    if not ind["areas"][0].get("age_sex"):
        return None
    ag = ind["person"]["age_groups"] + ["unknown"]
    tot = {sx: [sum(r["age_sex"][sx][a] for r in ind["areas"]) for a in ag] for sx in ("f", "m", "unknown")}
    fig, ax = plt.subplots(figsize=(6.5, 3.4))
    y = np.arange(len(ag))[::-1]; h = .27
    for k, (sx, c, lab) in enumerate((("f", BLUE, "Female"), ("m", ORANGE, "Male"), ("unknown", "#999", "Sex unknown"))):
        ax.barh(y + (1 - k) * h, tot[sx], height=h, color=c, label=lab)
    ax.set_yticks(y); ax.set_yticklabels([a if a != "unknown" else "Age unknown" for a in ag]); ax.grid(axis="x", color=GRID); ax.grid(axis="y", visible=False)
    ax.legend(frameon=False, loc="lower right"); ax.set_xlabel("Cases")
    ax.set_title(f"Cases by age group and sex, {place_title(ind)}", loc="left", color=INK, fontsize=10)
    fig.tight_layout(); fig.savefig(out); plt.close(fig)
    big = ag[int(np.argmax([sum(tot[s][i] for s in tot) for i in range(len(ag))]))]
    return {"title": "Cases by age and sex", "caption": "Cases by age group and sex; unknown age and sex shown as their own categories.",
            "alt": f"Grouped horizontal bars by age group; most cases in age group {big}."}


def deaths_weekly(ind, out):
    d = total(ind, "deaths")
    if d is None or not d.sum():
        return None
    days = [date.fromisoformat(x) for x in ind["days"]]
    start = days[0] - timedelta(days=days[0].weekday())
    wk = {}
    for i, v in enumerate(d):
        k = days[i] - timedelta(days=days[i].weekday()); wk[k] = wk.get(k, 0) + v
    ks = sorted(wk); last_partial = days[-1].weekday() != 6
    fig, ax = plt.subplots(figsize=(6.5, 2.8))
    ax.bar(range(len(ks)), [wk[k] for k in ks], color=[BLUE] * (len(ks) - 1) + [LIGHT if last_partial else BLUE], width=.7)
    for i, k in enumerate(ks):
        if wk[k]:
            ax.text(i, wk[k], fmt(wk[k]), ha="center", va="bottom", fontsize=8, color=INK)
    ax.set_xticks(range(len(ks))); ax.set_xticklabels([dlab(k) for k in ks], rotation=0)
    if len(ks) > 10:
        for t in ax.get_xticklabels()[1::2]:
            t.set_visible(False)
    ax.set_title(f"Deaths by week of death (week starting), {place_title(ind)}", loc="left", color=INK, fontsize=10)
    fig.tight_layout(); fig.savefig(out); plt.close(fig)
    nd = ind["severity"]["deaths"] - int(d.sum())
    return {"title": "Deaths by week", "caption": f"Deaths among cases and suspected cases by week of death (Monday start).{' The last week is partial (lighter bar).' if last_partial else ''} {fmt(nd)} deaths with no date not shown.",
            "alt": f"Weekly bar chart of deaths, {fmt(int(d.sum()))} dated deaths in total."}


def beds(ind, out):
    H = [h for h in (ind.get("hospitals") or []) if h.get("beds")]
    if not H:
        return None
    H = sorted(H, key=lambda h: -h["estimated_in_hospital"] / h["beds"])[:12]
    fig, ax = plt.subplots(figsize=(6.5, .32 * len(H) + 1))
    y = np.arange(len(H))[::-1]
    u = [100 * h["estimated_in_hospital"] / h["beds"] for h in H]
    ax.barh(y, u, color=[CRIT if v > 100 else SERIOUS if v >= 85 else BLUE for v in u], height=.65)
    for yi, h, v in zip(y, H, u):
        ax.text(v, yi, f" {v:.0f}% ({h['estimated_in_hospital']}/{h['beds']})" + (" ▲ over" if v > 100 else ""), va="center", fontsize=8, color=INK2)
    ax.axvline(100, color=INK, ls=(0, (4, 3)), lw=1)
    ax.set_yticks(y); ax.set_yticklabels([h["hospital"] for h in H]); ax.grid(axis="x", color=GRID); ax.grid(axis="y", visible=False)
    ax.set_xlim(0, max(140, max(u) * 1.3)); ax.set_xlabel("Estimated outbreak beds in use (%)")
    ax.set_title(f"Estimated bed use, {place_title(ind)}", loc="left", color=INK, fontsize=10)
    fig.tight_layout(); fig.savefig(out); plt.close(fig)
    s = ind["severity"]
    return {"title": "Estimated hospital bed use", "caption": f"Patients admitted with no outcome recorded, against outbreak beds: {fmt(s['estimated_in_hospital'])} of {fmt(s['outbreak_beds'])} overall. An estimate from the line list, not measured occupancy. Colour also labelled in text: '▲ over' marks hospitals above 100%.",
            "alt": f"Horizontal bars of estimated bed use for {len(H)} hospitals; {sum(v > 100 for v in u)} above 100%."}


FIGS = {"epicurve": "epicurve_onset.png", "trend": "trend_reporting.png", "map": "map_incidence.png", "areas": "cases_by_area.png",
        "age_sex": "age_sex.png", "deaths": "deaths_weekly.png", "beds": "bed_use.png"}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--workdir", required=True)
    ap.add_argument("--only", default=",".join(FIGS))
    ap.add_argument("--dpi", type=int, default=200)
    ap.add_argument("--annotate", action="append", default=[], help='"YYYY-MM-DD=label", repeatable')
    a = ap.parse_args()
    plt.rcParams["savefig.dpi"] = a.dpi
    ind = json.load(open(os.path.join(a.workdir, "indicators", "indicators.json"), encoding="utf-8"))
    od = os.path.join(a.workdir, "figures"); os.makedirs(od, exist_ok=True)
    ann = [(date.fromisoformat(x.split("=", 1)[0]), x.split("=", 1)[1]) for x in a.annotate]
    if not ann and ind.get("vaccination") and ind["vaccination"].get("start"):
        ann = [(date.fromisoformat(ind["vaccination"]["start"]), "Vaccination starts")]
    fj = os.path.join(od, "figures.json")
    meta = json.load(open(fj, encoding="utf-8")) if a.only and os.path.exists(fj) else {}
    for k in a.only.split(","):
        p = os.path.join(od, FIGS[k])
        f = {"epicurve": lambda: epicurve(ind, p, ann), "trend": lambda: trend(ind, p), "map": lambda: choropleth(ind, a.workdir, p),
             "areas": lambda: area_bars(ind, p), "age_sex": lambda: age_sex(ind, p), "deaths": lambda: deaths_weekly(ind, p), "beds": lambda: beds(ind, p)}[k]()
        if f:
            meta[k] = {"file": FIGS[k], **f}
            print(f"wrote figures/{FIGS[k]}: {f['title']}")
        else:
            print(f"skipped {k}: data not available")
    json.dump(meta, open(os.path.join(od, "figures.json"), "w", encoding="utf-8"), indent=2)


if __name__ == "__main__":
    main()
