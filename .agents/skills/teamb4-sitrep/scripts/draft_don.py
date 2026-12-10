#!/usr/bin/env python3
"""Draft every section of a Disease Outbreak News from the work folder:
Situation at a glance and Description of the situation (indicators.json),
Epidemiology and WHO advice (references/disease_library.json plus outbreak
features from the data), Public health response (actions.json), WHO risk
assessment (risks.rendered.json) and Further information (library links).

Usage:
    python draft_don.py --workdir W --don W/report/don.md
        [--country "Country"] [--notified "On 2 April 2026, the Ministry of Health notified WHO ..."]
        [--previous-don YYYY-MM-DD] [--out W/report/don.md]

Replaces the <!-- WRITE: --> block under each DON heading with drafted text and
adds <!-- REVIEW: --> notes (not shown in the HTML) where an expert must check. Every number comes from
the work folder. Facts the data cannot give (notification date and channel, risk
levels not yet assessed) are left as [MISSING: ...] markers, which stop
md_to_html.py until a person supplies them.

The draft follows the pattern of WHO DONs on large outbreaks: cumulative counts
with classification and date, fatality ratio with its denominator, geographic
spread by first-level area, the most recent period, then trend, severity,
response and risk. Edit the wording; do not change the numbers by hand.
"""
import argparse
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
LIBRARY = os.path.join(HERE, "..", "references", "disease_library.json")
MONTHS = "January February March April May June July August September October November December".split()


def jload(p):
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else None


def n(v):
    """WHO DON style: space as thousands separator."""
    return f"{int(round(v)):,}".replace(",", " ")


def d(s, year=True):
    y, m, dd = str(s)[:10].split("-")
    return f"{int(dd)} {MONTHS[int(m) - 1]}" + (f" {y}" if year else "")


def pct(x):
    return f"{x:.1f}%" if x < 10 else f"{round(x)}%"


def drange(a, b):
    """'22 and 28 April 2026' style range for 'between ... and ...'."""
    ya, ma, _ = str(a)[:10].split("-"); yb, mb, _ = str(b)[:10].split("-")
    if (ya, ma) == (yb, mb):
        return f"{int(str(a)[8:10])} and {d(b)}"
    return f"{d(a, ya != yb)} and {d(b)}"


def of_all(k, total, word):
    return f"all {total} {plural(word, total)}" if k == total else f"{k} of {total} {plural(word, total)}"


def plural(word, k):
    w = word.lower()
    return w if k == 1 else (w[:-1] + "ies" if w.endswith("y") else w if w.endswith("s") else w + "s")


def join(items):
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--workdir", required=True)
    ap.add_argument("--don", required=True, help="DON Markdown filled by report-assembly")
    ap.add_argument("--out")
    ap.add_argument("--country")
    ap.add_argument("--notified", help="sentence on how and when WHO was notified")
    ap.add_argument("--previous-don", help="date of the previous DON on this event")
    a = ap.parse_args()
    W = a.workdir
    I = jload(os.path.join(W, "indicators", "indicators.json"))
    R = jload(os.path.join(W, "risk", "risks.rendered.json"))
    A = jload(os.path.join(W, "actions", "actions.json"))
    m, c, se, sv = I["meta"], I["counts"], I["severity"], I.get("surveillance") or {}
    vac, ct, sero, gr, per = I.get("vaccination"), I.get("contacts"), I.get("serosurvey"), I.get("growth"), I.get("person") or {}
    L1, L2 = m["labels"]["area1"], m["labels"]["area2"]
    place, disease = m.get("place") or "the affected area", m.get("disease") or "the disease"
    country = a.country or m.get("country") or "[MISSING: country]"
    cut, pd_ = m["cutoff"], m["period_days"]
    cl = m.get("case_label", "confirmed")
    p0, p1 = m["period"]; q0, q1 = m["previous"]

    # ---- aggregate by first-level area
    a1 = {}
    for r in I["areas"]:
        x = a1.setdefault(r.get("area1") or place, {"cases": 0, "deaths": 0, "period": 0, "prev": 0, "pop": 0, "n2": 0, "n2_recent": 0})
        x["cases"] += r["cases"]; x["deaths"] += r.get("deaths") or 0; x["period"] += r.get("cases_period") or 0
        x["prev"] += r.get("cases_prev") or 0; x["pop"] += r.get("pop") or 0
        x["n2"] += r["cases"] > 0; x["n2_recent"] += (r.get("cases_period") or 0) > 0
    order = sorted(a1, key=lambda k: -a1[k]["cases"])
    top1 = order[0]
    a2 = sorted(I["areas"], key=lambda r: -(r.get("cases_period") or 0))
    new_a2 = [r["area2"] for r in I["areas"] if (r.get("cases_period") or 0) > 0 and r["cases"] == r["cases_period"]]
    quiet_a2 = [r["area2"] for r in I["areas"] if r["cases"] > 0 and not (r.get("cases_period") or 0)]
    first = m.get("first_case") or {}
    dc = se.get("deaths_among_cases")
    d_other = (se.get("deaths") or 0) - (dc or 0)
    chg = c.get("cases_change_pct")
    trend = ("rose" if chg > 10 else "fell" if chg < -10 else "were stable") if chg is not None else None

    # ---- risk sentence
    where = lambda c: f"at the {c.lower()} level" if c.lower() in ("national", "regional", "global") else f"in {c}"
    risk_s = "[MISSING: WHO's overall risk at national, regional and global level, with confidence]"
    if R:
        ov = R.get("overall", {})
        assessed = {k: v["level"] for k, v in ov.items() if v.get("level") not in (None, "Not assessed")}
        unassessed = [k for k, v in ov.items() if v.get("level") in (None, "Not assessed")]
        conf = (R.get("confidence") or {}).get("level")
        if assessed:
            risk_s = "WHO assesses the overall risk as " + join([f"{v.lower()} {where(k)}" for k, v in assessed.items()]) + (f", with {conf.lower()} confidence in the information available" if conf else "") + "."
            if unassessed:
                risk_s += f" [MISSING: risk at {join([u.lower() for u in unassessed])} level]"

    # ---- response clause
    resp = []
    if A:
        P = A.get("pillars", {})
        if "vaccination" in P: resp.append("vaccination")
        if "contact_tracing" in P: resp.append("contact tracing")
        if "surveillance" in P: resp.append("alert investigation")
        if "case_management" in P: resp.append("hospital care")
        for k in P:
            if P[k].get("from_log") and P[k]["pillar"] not in resp:
                resp.append(P[k]["pillar"].split(" (")[0].lower())
    resp_s = f"Response measures include {join(resp)}." if resp else "[MISSING: one sentence on the main response measures]"

    # ================= Situation at a glance
    g = []
    g.append(a.notified or f"[MISSING: date and channel of notification, for example 'On <date>, the Ministry of Health of {country} notified WHO of …']")
    if a.previous_don:
        g.append(f"Since the previous Disease Outbreak News on {d(a.previous_don)}, additional {cl} cases and deaths of {disease} have been reported in {place}.")
    s = f"As of {d(cut)}, {n(c['cases'])} {cl} cases"
    if dc is not None:
        s += f", including {n(dc)} deaths,"
    s += f" had been reported from {of_all(c['areas_affected'], c['areas_total'], L2)}"
    if len(a1) > 1:
        s += f" in {len(a1)} {plural(L1, len(a1))}"
    s += f" of {place}, {country}."
    if d_other > 0:
        s += f" A further {n(d_other)} deaths were recorded among suspected cases."
    g.append(s)
    if se.get("cfr_resolved") is not None:
        g.append(f"Among {cl} cases with a known outcome, {se['cfr_resolved']}% died; {pct(se['outcome_pending_pct'])} of {cl} cases have no outcome recorded yet, so this ratio may change.")
    if trend:
        g.append(f"Reported cases {trend} in the most recent week ({n(c['cases_period'])} between {drange(p0, p1)}, against {n(c['cases_prev'])} in the previous week)" +
                 (f", and cases were reported from {of_all(c['areas_affected_period'], c['areas_total'], L2)} during that week." if c.get("areas_affected_period") is not None else "."))
    if len(a1) > 1:
        g.append(f"{top1} {L1.lower()} accounts for {pct(100 * a1[top1]['cases'] / c['cases'])} of all {cl} cases.")
    cons = []
    if se.get("estimated_bed_use_pct") is not None and se["estimated_bed_use_pct"] >= 85:
        cons.append(f"an estimated {round(se['estimated_bed_use_pct'])}% of designated outbreak beds are occupied")
    if ct and ct.get("per_case") is not None and ct["per_case"] < 1:
        cons.append(f"fewer than one contact has been listed per case ({ct['per_case']})")
    if sero and (sero.get("never_notified_pct") or 0) >= 50:
        cons.append(f"a serosurvey suggests that many infections are not detected ({pct(sero['never_notified_pct'])} of antibody-positive people surveyed had never been notified as cases)")
    if cons:
        g.append("Pressure on the response is high: " + join(cons) + ".")
    g.append(resp_s)
    g.append(risk_s)
    glance = " ".join(g)

    # ================= Description of the situation
    D = []
    # 1. cumulative and recent
    s = f"As of {d(cut)}, a cumulative total of {n(c['cases'])} {cl} cases"
    if dc is not None:
        s += f", including {n(dc)} deaths,"
    s += f" had been reported in {place}, {country}"
    if first.get("date_onset"):
        s += f", since the first {cl} case developed symptoms on {d(first['date_onset'])}" + (f" in {first['area2']}" if first.get("area2") else "")
    s += "."
    if c.get("suspected"):
        s += f" A further {n(c['suspected'])} suspected cases were awaiting laboratory testing" + (f", most of them reported in the last few days" if (sv.get("awaiting_test_reported_last_days") or 0) > c["suspected"] / 2 else "") + "."
    if dc is not None and se.get("cfr_all_cases") is not None:
        s += (f" Deaths represent {se['cfr_all_cases']}% of all {cl} cases and {se['cfr_resolved']}% of {cl} cases with a known outcome;"
              f" {pct(se['outcome_pending_pct'])} of {cl} cases have no outcome recorded yet.")
    if d_other > 0:
        s += f" In addition, {n(d_other)} deaths occurred among suspected cases, for {n(se['deaths'])} deaths among {cl} and suspected cases."
    if se.get("deaths_not_a_case"):
        s += f" {n(se['deaths_not_a_case'])} deaths among people who tested negative are not included."
    D.append(s)
    if trend:
        s = (f"Between {drange(p0, p1)}, {n(c['cases_period'])} {cl} cases were reported, compared with {n(c['cases_prev'])} between {drange(q0, q1)}"
             + (f" ({chg:+.0f}%)" if chg is not None else "") + ".")
        if c.get("validated_change_pct") is not None:
            v = c["validated_change_pct"]
            s += f" Validated alerts, which do not depend on the delay between onset and reporting, {'rose' if v > 0 else 'fell'} by {abs(v):.0f}% over the same weeks."
        if gr and gr.get("doubling_days"):
            s += f" Between {drange(*gr['window'])}, daily cases by date of onset doubled about every {gr['doubling_days']} days."
        dl = (I.get("delays") or {}).get("onset_to_report")
        if dl:
            s += f" Cases are reported a median of {dl[0]:.0f} days after symptom onset, so counts for the most recent days are incomplete."
        D.append(s)
    # 2. geography
    if len(a1) > 1:
        parts = [f"{k} {n(a1[k]['cases'])} cases and {n(a1[k]['deaths'])} deaths" for k in order]
        D.append(f"{cl.capitalize()} cases have been reported from {of_all(c['areas_affected'], c['areas_total'], L2)} in {len(a1)} {plural(L1, len(a1))}. "
                 f"{top1} {L1.lower()} has reported the most, with {n(a1[top1]['cases'])} cases and {n(a1[top1]['deaths'])} deaths ({pct(100 * a1[top1]['cases'] / c['cases'])} of all cases). "
                 f"Cumulatively, by {L1.lower()}: " + "; ".join(parts) + ".")
        rec = sorted(a1, key=lambda k: -a1[k]["period"])
        s = (f"In the most recent week, {rec[0]} {L1.lower()} reported the most cases ({n(a1[rec[0]]['period'])}, {pct(100 * a1[rec[0]]['period'] / max(1, c['cases_period']))} of the week's total)"
             + (f", followed by {rec[1]} ({n(a1[rec[1]]['period'])})" if len(rec) > 1 else "") + ".")
    else:
        s = ""
    top2 = [r for r in a2[:2] if (r.get("cases_period") or 0) > 0]
    if top2:
        share = 100 * sum(r["cases_period"] for r in top2) / max(1, c["cases_period"])
        s += f" {join([r['area2'] for r in top2])} {plural(L2, len(top2))} together reported {pct(share)} of the week's cases."
    if quiet_a2:
        s += f" {c['areas_affected_period']} of the {c['areas_affected']} affected {plural(L2, c['areas_affected'])} reported at least one case in the most recent week; {len(quiet_a2)} ({join(quiet_a2[:5])}{', …' if len(quiet_a2) > 5 else ''}) reported none."
    else:
        s += f" Every affected {L2.lower()} reported at least one case in the most recent week."
    if new_a2:
        s += f" {len(new_a2)} {plural(L2, len(new_a2))} reported {'its' if len(new_a2) == 1 else 'their'} first cases during the week: {join(new_a2)}."
    D.append(s.strip())
    # 3. people and severity
    s = ""
    ma = per.get("median_age")
    if ma and ma[0] is not None:
        s += f"The median age of {cl} cases is {ma[0]:.0f} years (interquartile range {ma[1]:.0f}–{ma[2]:.0f})."
    bs = per.get("by_sex") or {}
    if bs.get("f") is not None and bs.get("m") is not None:
        s += f" {n(bs['f'])} cases are female and {n(bs['m'])} male" + (f"; sex is not recorded for {n(bs['unknown'])}." if bs.get("unknown") else ".")
    if se.get("admissions"):
        s += f" {n(se['admissions'])} people have been admitted to hospital, {n(se['admissions_period'])} of them in the most recent week (against {n(se['admissions_prev'])} the week before)."
        if se.get("estimated_bed_use_pct") is not None:
            ov = se.get("hospitals_over_capacity") or []
            s += (f" An estimated {n(se['estimated_in_hospital'])} patients occupy {round(se['estimated_bed_use_pct'])}% of {n(se['outbreak_beds'])} designated outbreak beds"
                  + (f", and {len(ov)} hospitals are estimated to be above capacity" if ov else "") + "; this estimate is based on the line list, not on bed counts.")
    if se.get("deaths_period") is not None:
        s += f" {n(se['deaths_period'])} deaths among {cl} and suspected cases were recorded in the most recent week, against {n(se['deaths_prev'])} the week before."
    if s:
        D.append(s.strip())
    # 4. detection and response context from the data
    s = ""
    if sv.get("tests_done"):
        s += f"{n(sv['tests_done'])} people have been tested" + (f"; {sv['positivity_period']}% of tests in the most recent week were positive, against {sv['positivity_prev']}% the week before" if sv.get("positivity_period") is not None else "") + "."
    if sero and sero.get("tested"):
        s += (f" In a serosurvey, {n(sero['positive'])} of {n(sero['tested'])} people tested ({pct(sero['positive_pct'])}) had antibodies, and {pct(sero['never_notified_pct'])} of them had never been notified as cases,"
              " which suggests that reported cases understate the number of infections.")
    if ct:
        s += f" {n(ct['listed'])} contacts have been listed ({ct['per_case']} per {cl} case); {n(ct['active'])} are under active follow-up and {pct(ct['lost_pct'])} have been lost to follow-up."
    if vac:
        s += f" Since {d(vac['start'])}, {n(vac['doses'])} vaccine doses have been given, covering an estimated {vac['coverage_pct']}% of the population with one dose."
    if s:
        D.append(s.strip())
    desc = "\n\n".join(D)

    # ================= library for background, advice, links
    lib = json.load(open(LIBRARY, encoding="utf-8"))["groups"]
    dl_ = (disease or "").lower()
    grp = next((g for g in lib if any(k in dl_ for k in g["match"])), lib[-1])
    review = f"<!-- REVIEW: drafted from references/disease_library.json (group '{grp['id']}'); a subject-matter expert must check it against current WHO guidance. -->"

    # ================= Epidemiology
    E = list(grp["epidemiology"]) or ["[MISSING: background on the disease (pathogen, transmission, incubation, severity, vaccines and treatment), from cited sources]"]
    dl = I.get("delays") or {}
    feats = []
    if dl.get("onset_to_death"):
        feats.append(f"the median time from symptom onset to death was {dl['onset_to_death'][0]:.0f} days")
    if dl.get("onset_to_recovery"):
        feats.append(f"the median time from onset to recovery was {dl['onset_to_recovery'][0]:.0f} days")
    if se.get("share_cases_admitted") is not None:
        feats.append(f"{pct(se['share_cases_admitted'])} of {cl} cases were admitted to hospital")
    if ma and ma[0] is not None:
        feats.append(f"half of {cl} cases were younger than {ma[0]:.0f} years")
    if feats:
        E.append(f"In this outbreak, among {cl} cases, " + join(feats) + ".")
    epi = review + "\n\n" + "\n\n".join(E)

    # ================= Public health response
    who = m.get("issuer") or ""
    if "," in who:
        body, of = [x.strip() for x in who.split(",", 1)]
        who = f"the {body} of {of}"
    who = who or f"the health authorities of {country}"
    items = []
    if sv.get("alerts"):
        items.append(f"Investigation of alerts: {n(sv['investigated'])} of {n(sv['alerts'])} alerts ({pct(sv['investigation_rate'])}) have been investigated.")
    if sv.get("tests_done"):
        rt = (dl.get("report_to_test") or [None])[0]
        items.append(f"Laboratory testing of {n(sv['tests_done'])} people" + (f", a median of {rt:.0f} day{'s' if rt != 1 else ''} after reporting" if rt is not None else "") + ".")
    if se.get("admissions"):
        items.append(f"Hospital care for {n(se['admissions'])} admitted patients" + (f", with {n(se['outbreak_beds'])} beds designated for the outbreak" if se.get("outbreak_beds") else "") + ".")
    if ct:
        items.append(f"Listing and follow-up of contacts: {n(ct['listed'])} contacts listed, of whom {n(ct['active'])} are under active follow-up.")
    if vac:
        items.append(f"Vaccination since {d(vac['start'])}: {n(vac['doses'])} doses given in {of_all(vac['areas_reached'], vac['areas_total'], L2)}.")
    if sero and sero.get("tested"):
        items.append(f"A serosurvey of {n(sero['tested'])} people to estimate the extent of undetected infection.")
    logged = []
    if A:
        for v in A.get("pillars", {}).values():
            for x in v.get("from_log", []):
                logged.append((x.get("date") or "9999", f"{x['action'][0].upper() + x['action'][1:]}" + (f" ({d(x['date'])})" if x.get("date") else "") + "."))
    items += [s for _, s in sorted(logged)]
    R_ = [f"{who[0].upper() + who[1:]}, with support from WHO and partners, has implemented response measures, including:", ""]
    R_ += [f"- {i}" for i in items] if items else ["- [MISSING: response measures by the national authorities, WHO and partners]"]
    if A and A.get("pillars_without_information"):
        R_.append("")
        R_.append(f"<!-- REVIEW: no information was supplied for: {', '.join(A['pillars_without_information'])}. Add measures from the response team or leave them out. -->")
    resp_txt = "\n".join(R_)

    # ================= WHO risk assessment
    sp = lambda s: re.sub(r"(\d),(?=\d{3})", r"\1 ", s)
    K = []
    if R:
        qs = R.get("risk_questions", [])
        ov = R.get("overall", {})
        todo = [k for k, v in ov.items() if v.get("level") in (None, "Not assessed")]
        for cat, v in ov.items():
            lvl = v.get("level")
            if cat in todo:
                continue
            cq = [q for q in qs if q.get("category") == cat]
            where = lambda c: f"at the {c.lower()} level" if c.lower() in ("national", "regional", "global") else f"in {c}"
            s = f"The overall risk {where(cat)} is assessed as {lvl.lower()}."
            if cq:
                lv = {q["risk"] for q in cq}
                names = [q["question"][0].lower() + q["question"][1:] for q in cq]
                if len(lv) == 1:
                    s += f" The {join(names)} were each assessed as {cq[0]['risk'].lower()}."
                else:
                    s += " " + "; ".join(f"the {nm} was assessed as {q['risk'].lower()}" for nm, q in zip(names, cq)).capitalize() + "."
            ev = [q["evidence"][0] for q in cq if q.get("evidence")]
            if ev:
                s += " This reflects the rapid growth and wide spread of the outbreak: " + sp("; ".join(e[0].lower() + e[1:] for e in ev)) + "."
            if v.get("reason"):
                s += f" {v['reason']}"
            elif not cq:
                s += f" [MISSING: reasons for the {cat.lower()} risk level, as agreed by the assessors]"
            K.append(s)
        if todo:
            K.append(f"[MISSING: risk level and reasons for {join([x.lower() for x in todo])}, as agreed by the assessors]")
        conf = R.get("confidence") or {}
        if conf.get("level"):
            K.append(f"Confidence in the available information is {conf['level'].lower()}: {conf.get('why', '')}.")
        K.append("WHO will continue to monitor the situation and review the risk assessment as new information becomes available.")
    else:
        K.append("[MISSING: WHO risk assessment; run scripts/suggest_risks.py and agree the levels with the assessors]")
    risk_txt = "\n\n".join(K)

    # ================= WHO advice
    adv = list(grp["advice"])
    if grp["travel"]:
        adv.append(grp["travel"] + " <!-- REVIEW: WHO's position on travel and trade is a WHO decision; confirm it. -->")
    advice = review + "\n\n" + "\n\n".join(adv)

    # ================= Further information
    links = grp["further_information"] + ([x for x in lib[-1]["further_information"] if x not in grp["further_information"]] if grp["id"] != "generic" else [])
    further = "\n".join(f"- [{t}]({u})" for t, u in links) + "\n\n<!-- REVIEW: add the latest situation report, rapid risk assessment and earlier DONs on this event; check every link. -->"

    md = open(a.don, encoding="utf-8").read()
    blocks = list(re.finditer(r"<!-- WRITE:.*?-->", md, flags=re.S))
    heads = [md.rfind("## ", 0, b.start()) for b in blocks]
    targets = {"## Situation at a glance": glance, "## Description of the situation": desc, "## Epidemiology": epi,
               "## Public health response": resp_txt, "## WHO risk assessment": risk_txt, "## WHO advice": advice,
               "## Further information": further}
    done = 0
    for b, h in sorted(zip(blocks, heads), key=lambda x: -x[0].start()):
        title = md[h:md.find("\n", h)].strip()
        if title in targets:
            md = md[:b.start()] + targets[title] + md[b.end():]; done += 1
    out = a.out or a.don
    open(out, "w", encoding="utf-8").write(md)
    miss = re.findall(r"\[MISSING:[^\]]*\]", "".join(targets.values()))
    words = len(re.sub(r"<!--.*?-->", "", "".join(targets.values()), flags=re.S).split())
    print(f"drafted {done} sections ({words} words; disease library group '{grp['id']}') into {out}")
    for x in miss:
        print("  to supply:", x)


if __name__ == "__main__":
    main()
