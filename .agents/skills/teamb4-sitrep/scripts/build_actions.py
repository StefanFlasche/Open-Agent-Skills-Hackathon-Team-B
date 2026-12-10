#!/usr/bin/env python3
"""Summarise response actions to date by pillar, with a timeline, from the data
and an optional actions log.

Usage:
    python build_actions.py --workdir WORKDIR [--log actions_log.csv]

The data shows some actions directly (alerts investigated, tests, admissions,
doses, contacts, surveys). Everything else (coordination, IPC, RCCE, burials,
points of entry, logistics, deployments, partners) must come from the log, a CSV
with columns: date, pillar, action, source  (optional: status, partner).
Pillar names are matched to references/pillars.json.

Writes WORKDIR/actions/actions.json and actions.md. Pillars with no
information are listed as gaps, never filled in.
"""
import argparse
import csv
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
PILLARS = json.load(open(os.path.join(HERE, "..", "references", "pillars.json"), encoding="utf-8"))["pillars"]


def match_pillar(name):
    n = re.sub(r"[^a-z]+", " ", name.lower()).strip()
    for p in PILLARS:
        if n == p["id"] or n in [s.lower() for s in p["synonyms"]] or n == p["name"].lower():
            return p["id"]
    for p in PILLARS:
        if any(s.lower() in n for s in p["synonyms"]):
            return p["id"]
    return "other"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--workdir", required=True)
    ap.add_argument("--log")
    a = ap.parse_args()
    I = json.load(open(os.path.join(a.workdir, "indicators", "indicators.json"), encoding="utf-8"))
    m, sv, se, vac, ct, sero = I["meta"], I["surveillance"], I["severity"], I.get("vaccination"), I.get("contacts"), I.get("serosurvey")
    days = I["days"]
    per = lambda k: sum(sum(v[-m["period_days"]:]) for v in I["series"].get(k, {}).values()) if k in I["series"] else None
    first = lambda k: next((days[i] for i in range(len(days)) if sum(v[i] for v in I["series"][k].values()) > 0), None) if k in I["series"] else None
    by = {p["id"]: {"pillar": p["name"], "from_data": [], "from_log": []} for p in PILLARS}
    by["other"] = {"pillar": "Other", "from_data": [], "from_log": []}
    tl = []

    # ---- evidence in the data
    if sv.get("alerts") is not None:
        by["surveillance"]["from_data"].append({"action": "Alert investigation and validation",
            "to_date": f"{sv.get('investigated', 0):,} of {sv['alerts']:,} alerts investigated ({sv.get('investigation_rate')}%)",
            "period": f"{per('investigated'):,} investigated" if per("investigated") is not None else None})
    tl.append({"date": m["start"], "event": "Surveillance data begin", "source": "data"})
    if m.get("first_case"):
        tl.append({"date": m["first_case"]["date_onset"], "event": f"Onset of first case ({m['first_case']['area2']})", "source": "data"})
    if sv.get("tests_done") is not None:
        d = I["delays"].get("report_to_test")
        by["laboratory"]["from_data"].append({"action": "Testing of validated alerts",
            "to_date": f"{sv['tests_done']:,} tested" + (f"; median {d[0]:.0f} day(s) from report to test" if d else ""),
            "period": f"{(per('cases_test') or 0) + (per('neg_test') or 0):,} tested" if "cases_test" in I["series"] else None})
    if se.get("admissions"):
        txt = f"{se['admissions']:,} admitted"
        if se.get("outbreak_beds"):
            txt += f"; {se['outbreak_beds']:,} outbreak beds designated; an estimated {se['estimated_in_hospital']:,} in hospital"
        by["case_management"]["from_data"].append({"action": "Hospital admission and care", "to_date": txt,
                                                   "period": f"{se['admissions_period']:,} admitted" if se.get("admissions_period") is not None else None})
        if first("admissions"):
            tl.append({"date": first("admissions"), "event": "First hospital admission", "source": "data"})
    if vac:
        by["vaccination"]["from_data"].append({"action": "Vaccination",
            "to_date": f"{vac['doses']:,} doses; {vac['areas_reached']} of {vac['areas_total']} areas reached; coverage {vac['coverage_pct']}%",
            "period": f"{vac['doses_period']:,} doses"})
        if vac.get("start"):
            tl.append({"date": vac["start"], "event": "Vaccination begins", "source": "data"})
    if ct:
        by["contact_tracing"]["from_data"].append({"action": "Contact listing and follow-up",
            "to_date": f"{ct['listed']:,} contacts listed ({ct['per_case']} per case); {ct['active']:,} under active follow-up; {ct['lost']:,} lost; {ct.get('became_cases') or 0:,} became cases",
            "period": None})
        if ct.get("first_contact_date"):
            tl.append({"date": ct["first_contact_date"], "event": "Earliest listed contact (tracing under way)", "source": "data"})
    if sero:
        by["research"]["from_data"].append({"action": "Serosurvey", "to_date": f"{sero['tested']:,} people tested; {sero['positive']:,} antibody-positive", "period": None})
        if sero.get("sampling"):
            tl.append({"date": sero["sampling"][0], "event": f"Serosurvey sampling begins (to {sero['sampling'][1]})", "source": "data"})

    # ---- log
    n_log = 0
    if a.log:
        for row in csv.DictReader(open(a.log, encoding="utf-8-sig")):
            pid = match_pillar(row.get("pillar", ""))
            item = {"date": row.get("date"), "action": row.get("action"), "source": row.get("source") or "actions log",
                    "status": row.get("status"), "partner": row.get("partner")}
            by[pid]["from_log"].append(item)
            if row.get("date"):
                tl.append({"date": row["date"], "event": row.get("action"), "source": item["source"], "pillar": by[pid]["pillar"]})
            n_log += 1
    tl.append({"date": m["cutoff"], "event": "Data cut-off", "source": "data"})
    tl.sort(key=lambda x: x["date"] or "")
    gaps = [v["pillar"] for k, v in by.items() if k != "other" and not v["from_data"] and not v["from_log"]]
    out = {"cutoff": m["cutoff"], "pillars": {k: v for k, v in by.items() if v["from_data"] or v["from_log"]},
           "timeline": tl, "pillars_without_information": gaps, "log_entries": n_log,
           "note": "Actions from the data are activity counts; actions from the log are as reported by the response team."}
    od = os.path.join(a.workdir, "actions"); os.makedirs(od, exist_ok=True)
    json.dump(out, open(os.path.join(od, "actions.json"), "w", encoding="utf-8"), indent=2)
    md = ["# Response actions to date", "", f"Data to {m['cutoff']}. {out['note']}", "", "## Timeline", "", "| Date | Event | Source |", "|---|---|---|"]
    md += [f"| {t['date']} | {t['event']} | {t['source']} |" for t in tl]
    md += ["", "## By pillar", ""]
    for k, v in out["pillars"].items():
        md.append(f"### {v['pillar']}")
        md += [f"- {x['action']}: {x['to_date']}" + (f" (latest period: {x['period']})" if x.get("period") else "") for x in v["from_data"]]
        md += [f"- {x['date'] or ''} {x['action']} ({x['source']})" for x in v["from_log"]]
        md.append("")
    md += ["## No information supplied", "", ", ".join(gaps) or "none"]
    open(os.path.join(od, "actions.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
    print(f"{sum(len(v['from_data']) for v in by.values())} actions from data, {n_log} from log; {len(tl)} timeline events")
    print("pillars with no information:", ", ".join(gaps) or "none")
    print(f"wrote {od}/actions.json and actions.md")


if __name__ == "__main__":
    main()
