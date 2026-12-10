#!/usr/bin/env python3
"""Draft a risk assessment from indicators.json, using the WHO categorical scales.

Usage:
    python suggest_risks.py --workdir WORKDIR [--category "Kirmi City"]

Writes WORKDIR/risk/risks.draft.json with:
  - risk_questions: the three standard RRA questions for the affected area,
    each with a suggested likelihood, consequences and the evidence behind them;
  - operational_risks: a short register of concrete risks for situation reports;
  - confidence: a suggested confidence level from data completeness;
  - categories: the affected area, plus placeholders for other categories
    (neighbours, region, global) that need information the data does not hold.

Every suggestion is a DRAFT: the rule used and the evidence are recorded so a
person can agree or change it. render_risks.py then computes risk levels.
"""
import argparse
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
SC = json.load(open(os.path.join(HERE, "..", "references", "scales.json"), encoding="utf-8"))
LIK, CON = SC["likelihood"], SC["consequences"]


def clamp(i, n=5):
    return max(0, min(n - 1, i))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--workdir", required=True)
    ap.add_argument("--category", help="name of the affected-area category (default: place)")
    a = ap.parse_args()
    I = json.load(open(os.path.join(a.workdir, "indicators", "indicators.json"), encoding="utf-8"))
    m, c, sv, se = I["meta"], I["counts"], I["surveillance"], I["severity"]
    vac, ct, sero, gr = I.get("vaccination"), I.get("contacts"), I.get("serosurvey"), I.get("growth")
    place = a.category or m.get("place") or "Affected area"
    chg, vchg = c.get("cases_change_pct"), c.get("validated_change_pct")
    bed = se.get("estimated_bed_use_pct")
    over = se.get("hospitals_over_capacity") or []
    ev = lambda *xs: [x for x in xs if x]

    # ---------- Q1 risk to human health
    if chg is not None and chg > 10 and (vchg is None or vchg > 0):
        l1, why = 4, "cases reported rose week on week"
    elif c["cases_period"]:
        l1, why = 3, "cases are still being reported"
    elif c["cases_prev"]:
        l1, why = 2, "no cases in the latest period, some in the previous"
    else:
        l1, why = 1, "no recent cases"
    pts = sum([bool(bed and bed >= 100), bool(se.get("cfr_resolved") and se["cfr_resolved"] >= 5),
               bool(se.get("deaths_period") is not None and se.get("deaths_prev") is not None and se["deaths_period"] > se["deaths_prev"]),
               bool(se.get("share_cases_admitted") and se["share_cases_admitted"] >= 10)])
    c1 = [1, 2, 3, 3, 4][pts]
    q1 = {"id": "Q1", "question": "Risk to human health", "category": place,
          "likelihood": LIK[l1], "consequences": CON[c1],
          "rule": f"likelihood: {why}; consequences: {pts} of 4 severity signals (bed use ≥100%, deaths ÷ resolved cases ≥5%, deaths rising, ≥10% of cases admitted)",
          "evidence": ev(f"{c['cases_period']:,} cases reported in the latest {m['period_days']} days against {c['cases_prev']:,} before" + (f" ({chg:+.0f}%)" if chg is not None else ""),
                         f"validated alerts {vchg:+.0f}% week on week" if vchg is not None else None,
                         f"doubling time about {gr['doubling_days']} days ({gr['window'][0]} to {gr['window'][1]})" if gr and gr.get("doubling_days") else None,
                         f"{se['deaths']:,} deaths, {se.get('deaths_period')} in the latest period against {se.get('deaths_prev')} before" if se.get("deaths_period") is not None else f"{se['deaths']:,} deaths",
                         f"deaths ÷ all cases {se['cfr_all_cases']}%, ÷ cases with an outcome {se['cfr_resolved']}% ({se['outcome_pending_pct']}% of outcomes pending)" if se.get("cfr_resolved") is not None else None,
                         f"estimated {bed}% of outbreak beds in use; {len(over)} hospitals above 100%" if bed is not None else None)}

    # ---------- Q2 risk of event spread
    share = c["areas_affected_period"] / c["areas_total"] if c["areas_total"] else 0
    l2 = 4 if share >= .8 and (chg or 0) > 10 else 3 if share >= .5 else 2 if c["areas_affected_period"] else 1
    if sero and (sero.get("never_notified_pct") or 0) >= 50:
        l2 = clamp(l2 + 1)
    c2 = 3 if gr and gr.get("doubling_days") and gr["doubling_days"] < 10 else 2
    q2 = {"id": "Q2", "question": "Risk of event spread", "category": place,
          "likelihood": LIK[l2], "consequences": CON[c2],
          "rule": "likelihood: share of areas with cases in the latest period, raised one step if most infections go unnotified; consequences: Major if cases double in under 10 days. Spread beyond the data's area needs mobility and connectivity information the data does not hold.",
          "evidence": ev(f"{c['areas_affected_period']} of {c['areas_total']} {m['labels']['area2'].lower()}s reported cases in the latest period",
                         f"{sero['never_notified_pct']}% of antibody-positive surveyed contacts were never notified" if sero and sero.get("never_notified_pct") is not None else None,
                         f"doubling time about {gr['doubling_days']} days" if gr and gr.get("doubling_days") else None)}

    # ---------- Q3 insufficient control capacity
    gaps = []
    if ct and ct.get("per_case") is not None and ct["per_case"] < 1:
        gaps.append(f"{ct['per_case']} contacts listed per case")
    if ct and (ct.get("lost_pct") or 0) > 10:
        gaps.append(f"{ct['lost_pct']}% of contacts lost to follow-up")
    if len(sv.get("areas_below_90pct") or []) >= 3:
        gaps.append(f"{len(sv['areas_below_90pct'])} areas investigate under 90% of alerts")
    if bed is not None and bed >= 85:
        gaps.append(f"estimated bed use {bed}%")
    if vac and vac.get("coverage_pct") is not None and vac["coverage_pct"] < 25 and (vac.get("days_to_full_coverage") or 0) > 90:
        gaps.append(f"vaccine coverage {vac['coverage_pct']}%, ~{vac['days_to_full_coverage']} days to full coverage at current supply")
    d = I["delays"].get("report_to_test")
    if d and d[0] > 2:
        gaps.append(f"median {d[0]:.0f} days from report to test")
    l3 = [1, 1, 2, 3, 4, 4, 4][min(len(gaps), 6)]
    c3 = 3 if (bed or 0) >= 100 or (gr and gr.get("doubling_days") and gr["doubling_days"] < 10) else 2
    q3 = {"id": "Q3", "question": "Risk of insufficient control capacities", "category": place,
          "likelihood": LIK[l3], "consequences": CON[c3],
          "rule": "likelihood: number of capacity gaps found in the data (0–1 Unlikely, 2 Likely, 3 Highly likely, 4+ Almost certain); consequences: Major if beds are over capacity or cases double in under 10 days",
          "evidence": gaps or ["no capacity gap found in the data available"]}

    # ---------- operational register (situation reports)
    ops = []

    def op(id_, name, l, cq, why, impact):
        ops.append({"id": id_, "name": name, "likelihood": LIK[clamp(l)], "consequences": CON[clamp(cq)], "evidence": why, "impact": impact})
    op("R1", "Sustained rapid growth of cases", l1, 3, q1["evidence"][0], "Pressure rises on every service at once")
    if bed is not None:
        op("R2", "Hospital demand exceeds outbreak beds", 4 if bed >= 100 else 3 if bed >= 85 else 2 if bed >= 60 else 1, 4,
           f"estimated {bed}% of beds in use; {len(over)} hospitals above 100%", "Patients may not get the care they need")
    if se.get("outcome_pending_pct") is not None:
        op("R3", "Deaths rise as pending outcomes resolve", 4 if se["outcome_pending_pct"] > 30 and (se.get("deaths_period") or 0) > (se.get("deaths_prev") or 0) else 3 if se["outcome_pending_pct"] > 30 else 2, 4,
           f"{se['outcome_pending_pct']}% of cases without an outcome; deaths {se.get('deaths_prev')} → {se.get('deaths_period')}", "Loss of life; loss of public confidence")
    if sero and sero.get("never_notified_pct") is not None:
        op("R4", "Undetected community transmission", 3 if sero["never_notified_pct"] >= 50 else 2, 2,
           f"{sero['never_notified_pct']}% of antibody-positive contacts never notified", "Counts understate spread; measures may be mis-targeted")
    if vac:
        op("R5", "Vaccination too slow to affect this wave", 3 if (vac.get("days_to_full_coverage") or 0) > 90 else 2, 3,
           f"coverage {vac['coverage_pct']}%; ~{vac.get('days_to_full_coverage')} days to full coverage at current supply", "Little protection during the peak")
    if ct:
        op("R6", "Contact tracing overwhelmed", 4 if (ct.get("per_case") or 9) < 1 else 2, 2,
           f"{ct['per_case']} contacts per case; {ct['lost_pct']}% lost to follow-up", "Transmission chains missed")
    if sv.get("areas_below_90pct") is not None:
        n = len(sv["areas_below_90pct"])
        op("R7", "Surveillance gaps hide local hotspots", 3 if n >= 5 else 2 if n else 0, 2, f"{n} areas investigate under 90% of alerts", "Under-counted areas miss resources")
    if d:
        op("R8", "Laboratory capacity overwhelmed", 1 if d[0] <= 1 else 2, 2, f"median {d[0]:.0f} day(s) from report to test", "Delayed confirmation and case management")

    # ---------- confidence
    comp = I.get("completeness", {})
    low_fields = [k for k, v in comp.items() if k in ("date_onset", "date_report", "age", "sex") and v is not None and v < 80]
    ref = m.get("reference_totals") or {}
    gap = abs(c["cases"] - ref["confirmed"]) / ref["confirmed"] if ref.get("confirmed") else 0
    conf = "Low" if low_fields or gap > .02 else "Moderate"
    conf_why = ("key fields under 80% complete: " + ", ".join(low_fields)) if low_fields else (f"case count differs from the reference by {100 * gap:.1f}%" if gap > .02 else
               "line list largely complete and reconciled, but a single data source, recent data incomplete and outcomes pending")

    out = {"scales": "references/scales.json", "status": "DRAFT: suggested from data; a person must review every score",
           "event": {"disease": m.get("disease"), "place": place, "country": m.get("country"), "cutoff": m["cutoff"]},
           "categories": [{"name": place, "description": "Area covered by the data", "assessed": True},
                          {"name": "Neighbouring areas / countries", "description": "Needs mobility and response-capacity information", "assessed": False},
                          {"name": "Regional", "description": "Needs regional context", "assessed": False},
                          {"name": "Global", "description": "Needs global context", "assessed": False}],
           "risk_questions": [q1, q2, q3], "operational_risks": ops,
           "confidence": {"category": place, "level": conf, "why": conf_why}}
    os.makedirs(os.path.join(a.workdir, "risk"), exist_ok=True)
    p = os.path.join(a.workdir, "risk", "risks.draft.json")
    json.dump(out, open(p, "w", encoding="utf-8"), indent=2)
    for q in (q1, q2, q3):
        print(f"{q['id']} {q['question']}: {q['likelihood']} x {q['consequences']}")
    print(f"{len(ops)} operational risks; confidence {conf}")
    print(f"wrote {p}. Review, copy to risks.json with your changes, then run render_risks.py.")


if __name__ == "__main__":
    main()
