#!/usr/bin/env python3
"""Validate a risk assessment, compute risk levels from the matrix, and render it.

Usage:
    python render_risks.py --workdir WORKDIR [--input risk/risks.json]

Input defaults to WORKDIR/risk/risks.json, else risks.draft.json. Every
likelihood and consequence must be one of the labels in references/scales.json;
the risk level is always looked up in the matrix, never typed by hand. A stated
"risk" that disagrees with the matrix is reported. The overall risk for a
category is the highest level among its questions unless the input gives
"overall": {"<category>": {"level": ..., "reason": ...}}.

Writes WORKDIR/risk/risks.rendered.json, risks.md and risk_matrix.png.
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SC = json.load(open(os.path.join(HERE, "..", "references", "scales.json"), encoding="utf-8"))
LIK, CON, LEV = SC["likelihood"], SC["consequences"], SC["levels"]


def level(l, c):
    return SC["matrix"][l][CON.index(c)]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--workdir", required=True)
    ap.add_argument("--input")
    a = ap.parse_args()
    rd = os.path.join(a.workdir, "risk")
    src = a.input or next(p for p in (os.path.join(rd, "risks.json"), os.path.join(rd, "risks.draft.json")) if os.path.exists(p))
    R = json.load(open(src, encoding="utf-8"))
    errors, notes = [], []
    for kind in ("risk_questions", "operational_risks"):
        for r in R.get(kind, []):
            if r["likelihood"] not in LIK or r["consequences"] not in CON:
                errors.append(f"{r['id']}: likelihood must be one of {LIK} and consequences one of {CON}")
                continue
            lv = level(r["likelihood"], r["consequences"])
            if r.get("risk") and r["risk"] != lv:
                notes.append(f"{r['id']}: stated risk '{r['risk']}' differs from the matrix ('{lv}'); the matrix value is used")
            r["risk"] = lv
    if errors:
        print("\n".join("ERROR: " + e for e in errors)); sys.exit(1)
    overall = {}
    for cat in R.get("categories", []):
        qs = [q for q in R.get("risk_questions", []) if q.get("category") == cat["name"]]
        given = (R.get("overall") or {}).get(cat["name"])
        if given:
            overall[cat["name"]] = {"level": given["level"], "reason": given.get("reason", ""), "rule": "set by assessors"}
        elif qs:
            overall[cat["name"]] = {"level": max((q["risk"] for q in qs), key=LEV.index), "reason": "", "rule": "highest level among the risk questions"}
        else:
            overall[cat["name"]] = {"level": "Not assessed", "reason": cat.get("description", ""), "rule": ""}
    R["overall"] = overall
    json.dump(R, open(os.path.join(rd, "risks.rendered.json"), "w", encoding="utf-8"), indent=2)

    # ---- markdown
    md = [f"# Risk assessment: {R['event'].get('disease') or ''}, {R['event'].get('place')}", "",
          f"Data to {R['event']['cutoff']}. Status: {R.get('status', '')}", "",
          "## Overall risk and confidence", "", "| Category | Overall risk | Confidence |", "|---|---|---|"]
    conf = R.get("confidence", {})
    for cat, o in overall.items():
        md.append(f"| {cat} | **{o['level']}** | {conf.get('level') if conf.get('category') == cat else '–'} |")
    if conf:
        md += ["", f"Confidence ({conf.get('category')}): {conf.get('level')}. {conf.get('why', '')}"]
    md += ["", "## Risk questions", "", "| Risk question | Category | Likelihood | Consequences | Risk | Rationale |", "|---|---|---|---|---|---|"]
    for q in R.get("risk_questions", []):
        md.append(f"| {q['question']} | {q['category']} | {q['likelihood']} | {q['consequences']} | **{q['risk']}** | " + "; ".join(q.get("evidence", [])) + " |")
    if R.get("operational_risks"):
        md += ["", "## Operational risk register", "", "| ID | Risk | Likelihood | Consequences | Risk | Evidence | Impact |", "|---|---|---|---|---|---|---|"]
        for r in sorted(R["operational_risks"], key=lambda r: (-LEV.index(r["risk"]), r["id"])):
            md.append(f"| {r['id']} | {r['name']} | {r['likelihood']} | {r['consequences']} | **{r['risk']}** | {r.get('evidence', '')} | {r.get('impact', '')} |")
    md += ["", "## Scales", "", "Likelihood: " + ", ".join(LIK) + ". Consequences: " + ", ".join(CON) + ". Risk is looked up in the matrix in references/scales.json."]
    if notes:
        md += ["", "## Notes", ""] + [f"- {n}" for n in notes]
    open(os.path.join(rd, "risks.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")

    # ---- matrix figure
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, ax = plt.subplots(figsize=(6.2, 4.6))
        for li, l in enumerate(LIK):
            for ci, c in enumerate(CON):
                ax.add_patch(plt.Rectangle((ci, li), .96, .96, color=SC["level_colours"][level(l, c)], alpha=.45, lw=0))
        items = [(q["id"], q) for q in R.get("risk_questions", [])] + [(r["id"], r) for r in R.get("operational_risks", [])]
        cells = {}
        for id_, r in items:
            cells.setdefault((CON.index(r["consequences"]), LIK.index(r["likelihood"])), []).append(id_)
        for (ci, li), ids in cells.items():
            for k, id_ in enumerate(ids):
                x = ci + .48 + (k % 3 - (min(len(ids), 3) - 1) / 2) * .3
                y = li + .48 + (k // 3) * .3 - (len(ids) > 3) * .15
                ax.text(x, y, id_, ha="center", va="center", fontsize=8, fontweight="bold",
                        bbox=dict(boxstyle="circle,pad=0.25", fc="white", ec="#191919", lw=.8))
        ax.set_xlim(0, 5); ax.set_ylim(0, 5)
        ax.set_xticks([i + .48 for i in range(5)]); ax.set_xticklabels(CON, fontsize=8)
        ax.set_yticks([i + .48 for i in range(5)]); ax.set_yticklabels(LIK, fontsize=8)
        ax.set_xlabel("Consequences"); ax.set_ylabel("Likelihood")
        for s in ax.spines.values():
            s.set_visible(False)
        ax.tick_params(length=0)
        from matplotlib.patches import Patch
        ax.legend(handles=[Patch(color=SC["level_colours"][l], alpha=.6, label=l) for l in LEV], ncol=4, frameon=False,
                  loc="upper center", bbox_to_anchor=(.5, -.14), fontsize=8)
        ax.set_title(f"Risk matrix, data to {R['event']['cutoff']}", loc="left", fontsize=10)
        fig.tight_layout(); fig.savefig(os.path.join(rd, "risk_matrix.png"), dpi=200); plt.close(fig)
    except ImportError:
        notes.append("matplotlib not installed: no matrix figure")
    for cat, o in overall.items():
        print(f"overall risk, {cat}: {o['level']}")
    for n in notes:
        print("NOTE:", n)
    print(f"wrote {rd}/risks.rendered.json, risks.md" + (", risk_matrix.png" if os.path.exists(os.path.join(rd, "risk_matrix.png")) else ""))


if __name__ == "__main__":
    main()
