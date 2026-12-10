#!/usr/bin/env python3
"""Fill a Markdown report template with numbers, tables and figures from the
shared skills' outputs, leaving <!-- WRITE: ... --> blocks for the writer.

Usage:
    python fill_template.py --workdir W --template T.md --out W/report/name.md [--set key=value ...]

Placeholders (see references/placeholders.md):
  {{path}}            a value: indicators.json path (headline.cases.period), or
                      risk.*, actions.*, set.* (from --set); numbers get thousands separators
  {{date:path}}       ISO date -> "28 April 2026"
  {{fig:key}}         figure from figures/figures.json as image + numbered caption
  {{table:name}}      generated Markdown table (headline, areas, areas_top, severity,
                      risk_questions, risk_overall, operational_risks, actions, dq_changes, dq_stages)
  {{list:name}}       bullet list (flags, timeline, no_info, risk_evidence_Q1..Q3)
  {{?path}} ... {{/path}}   keep the block only if the value exists and is not empty/zero
Unresolved placeholders become [MISSING: ...] and are listed on the console.
"""
import argparse
import json
import os
import re

SEP = ","  # thousands separator; --thousands space for WHO DON style
MONTHS = "January February March April May June July August September October November December".split()


def jload(p):
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else None


def fnum(v):
    if isinstance(v, bool) or v is None:
        return str(v)
    if isinstance(v, int):
        return f"{v:,}".replace(",", SEP)
    if isinstance(v, float):
        return (f"{v:,.0f}" if abs(v) >= 100 else f"{v:,.1f}".rstrip("0").rstrip(".")).replace(",", SEP)
    return str(v)


def fdate(s):
    y, m, d = str(s)[:10].split("-")
    return f"{int(d)} {MONTHS[int(m) - 1]} {y}"


def frange(a, b):
    x, y = fdate(a), fdate(b)
    xd, xm, _ = x.split(" "); _, ym, _ = y.split(" ")
    return f"{xd}–{y}" if xm == ym else f"{xd} {xm}–{y}"


def md_table(head, rows):
    out = ["| " + " | ".join(head) + " |", "|" + "|".join("---" for _ in head) + "|"]
    out += ["| " + " | ".join("" if c is None else fnum(c) for c in r) + " |" for r in rows]
    return "\n".join(out)


def build_context(W, sets):
    I = jload(os.path.join(W, "indicators", "indicators.json")) or {}
    ctx = dict(I)
    ctx["headline"] = {h["id"]: h for h in I.get("headline", [])}
    ctx["risk"] = jload(os.path.join(W, "risk", "risks.rendered.json"))
    ctx["actions"] = jload(os.path.join(W, "actions", "actions.json"))
    ctx["figures"] = jload(os.path.join(W, "figures", "figures.json")) or {}
    ctx["dq"] = jload(os.path.join(W, "dq", "dq_report.json"))
    ctx["set"] = sets
    if ctx["risk"]:
        ctx["risk"]["q"] = {q["id"]: q for q in ctx["risk"].get("risk_questions", [])}
    return ctx


def get(ctx, path):
    cur = ctx
    for part in path.split("."):
        if isinstance(cur, dict) and part in cur:
            cur = cur[part]
        elif isinstance(cur, list) and part.isdigit() and int(part) < len(cur):
            cur = cur[int(part)]
        else:
            return None
    return cur


def tables(ctx, name, W):
    m = ctx.get("meta", {}); L = m.get("labels", {"area1": "Area 1", "area2": "Area 2"})
    per, prev = m.get("period", ["", ""]), m.get("previous", ["", ""])
    pl = frange(per[0], per[1]) if per[0] else "period"
    if name == "headline":
        return md_table(["Indicator", "Cumulative", f"Latest {m.get('period_days', 7)} days", "Previous", "Change", "Note"],
                        [[h["label"], h["cumulative"], h["period"], h["previous"],
                          "" if h.get("change_pct") is None else f"{h['change_pct']:+.0f}%", h.get("note", "")] for h in ctx.get("headline", {}).values()])
    if name in ("areas", "areas_top"):
        rows = sorted(ctx.get("areas", []), key=lambda a: (-a["cases"]))
        if name == "areas_top":
            rows = rows[:10]
        return md_table([L["area1"], L["area2"], "Cases", f"Cases, {pl}", "Cases, previous", "Per 100,000", "Deaths"],
                        [[a.get("area1"), a["area2"], a["cases"], a.get("cases_period"), a.get("cases_prev"),
                          round(1e5 * a["cases"] / a["pop"], 1) if a.get("pop") else "", a.get("deaths")] for a in rows])
    if name == "areas1":
        agg = {}
        for r in ctx.get("areas", []):
            x = agg.setdefault(r.get("area1") or "", [0, 0, 0])
            x[0] += r["cases"]; x[1] += r.get("deaths") or 0; x[2] += r.get("cases_period") or 0
        tot = [sum(v[i] for v in agg.values()) for i in range(3)]
        rows = [[k, v[0], f"{100 * v[0] / max(1, tot[0]):.0f}%", v[1], v[2]] for k, v in sorted(agg.items(), key=lambda kv: -kv[1][0])]
        return md_table([L["area1"], "Cases", "Share of cases", "Deaths (cases and suspected)", f"Cases, {pl}"], rows + [["**Total**", f"**{fnum(tot[0])}**", "**100%**", f"**{fnum(tot[1])}**", f"**{fnum(tot[2])}**"]])
    if name == "severity":
        s = ctx.get("severity", {})
        return md_table(["Measure", "Value"], [["Deaths (cumulative)", s.get("deaths")], ["Deaths, latest period / previous", f"{s.get('deaths_period')} / {s.get('deaths_prev')}"],
                        ["Deaths ÷ all cases", f"{s.get('cfr_all_cases')}%"], ["Deaths ÷ cases with a known outcome", f"{s.get('cfr_resolved')}%"],
                        ["Cases with no outcome yet", f"{s.get('outcome_pending_pct')}%"], ["Hospital admissions", s.get("admissions")]]
                        + ([["Estimated outbreak bed use", f"{s['estimated_bed_use_pct']}%"]] if s.get("estimated_bed_use_pct") is not None else []))
    R = ctx.get("risk") or {}
    if name == "risk_questions" and R:
        return md_table(["Risk question", "Category", "Likelihood", "Consequences", "Risk", "Evidence"],
                        [[q["question"], q.get("category"), q["likelihood"], q["consequences"], q.get("risk"), "; ".join(q.get("evidence", []))] for q in R.get("risk_questions", [])])
    if name == "risk_overall" and R:
        conf = R.get("confidence") or {}
        return md_table(["Category", "Overall risk", "Confidence", "Basis"],
                        [[k, v.get("level"), conf.get("level") if k == conf.get("category") else "", v.get("reason") or v.get("rule")] for k, v in R.get("overall", {}).items()])
    if name == "operational_risks" and R:
        return md_table(["Risk", "Likelihood", "Consequences", "Level", "Evidence"],
                        [[f"{r['id']} {r['name']}", r["likelihood"], r["consequences"], r.get("risk"), r.get("evidence")] for r in R.get("operational_risks", [])])
    A = ctx.get("actions") or {}
    if name == "actions" and A:
        rows = []
        for v in A.get("pillars", {}).values():
            rows += [[v["pillar"], x["action"], x["to_date"], "data"] for x in v.get("from_data", [])]
            rows += [[v["pillar"], x["action"], x.get("date") or "", x.get("source")] for x in v.get("from_log", [])]
        return md_table(["Pillar", "Action", "To date / date", "Source"], rows)
    dq = ctx.get("dq") or {}
    if name == "dq_changes" and dq:
        return md_table(["Column", "Records changed", "How"], [[c["column"], c["changed"], c["how"]] for c in dq.get("changes", []) if c.get("changed")])
    if name == "dq_stages" and dq:
        st = dq.get("stages", [])
        keys = [k for k, v in (st[0] if st else {}).items() if isinstance(v, (int, float)) and any(s.get(k) for s in st)]
        return md_table(["Check"] + [s["stage"] for s in st], [[k.replace("_", " ")] + [s.get(k) for s in st] for k in keys])
    return None


def lists(ctx, name):
    if name == "flags":
        return "\n".join(f"- {f}" for f in ctx.get("flags", []))
    A = ctx.get("actions") or {}
    if name == "timeline" and A:
        return "\n".join(f"- **{fdate(t['date'])}**: {t['event']}" + ("" if t["source"] == "data" else f" ({t['source']})") for t in A.get("timeline", []) if t.get("date"))
    if name == "no_info" and A:
        return "\n".join(f"- {p}" for p in A.get("pillars_without_information", []))
    mm = re.fullmatch(r"risk_evidence_(Q\d)", name)
    if mm and ctx.get("risk"):
        q = ctx["risk"]["q"].get(mm.group(1))
        return "\n".join(f"- {e}" for e in (q or {}).get("evidence", []))
    return None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--workdir", required=True)
    ap.add_argument("--template", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--thousands", choices=["comma", "space"], default="comma", help="thousands separator (DONs use space)")
    ap.add_argument("--set", action="append", default=[], help="key=value, used as {{set.key}}")
    a = ap.parse_args()
    global SEP
    SEP = " " if a.thousands == "space" else ","
    sets = dict(s.split("=", 1) for s in a.set)
    ctx = build_context(a.workdir, sets)
    t = open(a.template, encoding="utf-8").read()
    missing = []

    # conditionals (innermost first)
    def cond(mm):
        v = get(ctx, mm.group(1))
        return mm.group(2) if v not in (None, "", 0, [], {}) else ""
    for _ in range(5):
        t = re.sub(r"\{\{\?([\w.]+)\}\}(.*?)\{\{/\1\}\}", cond, t, flags=re.S)
    fig_n = [0]

    def sub(mm):
        kind, key = (mm.group(1) or ""), mm.group(2)
        if kind == "fig":
            f = ctx["figures"].get(key)
            if not f:
                missing.append(mm.group(0)); return f"[MISSING: figure {key}]"
            fig_n[0] += 1
            rel = os.path.relpath(os.path.join(a.workdir, "figures", f["file"]), os.path.dirname(os.path.abspath(a.out))).replace(os.sep, "/")
            return f"![{f['alt']}]({rel})\n\n*Figure {fig_n[0]}. {f['title']}. {f['caption']}*"
        if kind == "table":
            r = tables(ctx, key, a.workdir)
        elif kind == "list":
            r = lists(ctx, key)
        elif kind == "date":
            v = get(ctx, key); r = fdate(v) if v else None
        else:
            v = get(ctx, key); r = None if v is None else fnum(v)
        if r is None:
            missing.append(mm.group(0)); return f"[MISSING: {key}]"
        return r
    t = re.sub(r"\{\{(?:(fig|table|list|date):)?([\w.]+)\}\}", sub, t)
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    open(a.out, "w", encoding="utf-8").write(t)
    n_write = len(re.findall(r"<!-- WRITE:", t))
    print(f"wrote {a.out}: {fig_n[0]} figures, {n_write} WRITE blocks to fill")
    if missing:
        print("MISSING (no data; remove the sentence or supply it):", ", ".join(sorted(set(missing))))


if __name__ == "__main__":
    main()
