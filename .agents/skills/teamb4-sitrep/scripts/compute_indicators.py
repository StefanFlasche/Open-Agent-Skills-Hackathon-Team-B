#!/usr/bin/env python3
"""Compute the situation report indicators file from the processed outbreak workbook.

Usage:

    python3 compute_indicators.py --workbook <workbook.xlsx> --out <indicators.json>
        [--cut-off YYYY-MM-DD] [--period-days 7]

--workbook is the processed workbook, or a folder that holds exactly one .xlsx
file. The script removes duplicate line-list records, computes every indicator
and writes one JSON file of aggregates. No names, no record identifiers and no
row-level data are written. Nothing is written next to the workbook.

Requires pandas and openpyxl. Makes no network calls.
"""
import argparse
import glob
import itertools
import json
import math
import os
import sys

try:
    import numpy as np
    import pandas as pd
    import openpyxl  # noqa: F401  (pandas needs it to read .xlsx)
except ImportError as err:
    sys.exit(f"Missing Python package: {err.name}. This script needs pandas and openpyxl "
             "(pip install pandas openpyxl). If they cannot be installed, stop and tell the user.")

SCHEMA_VERSION = "0.1"
AGE_BINS = [0, 5, 15, 65, 200]
AGE_LABELS = ["0-4", "5-14", "15-64", "65+"]
PROVISIONAL_ONSET_DAYS = 7      # onset-date counts in the last N days are incomplete
FOLLOW_UP_DAYS = 14             # contact counted as under active follow-up for N days
INVESTIGATION_TARGET = 90.0     # our threshold, not an official target


def dedup_linelist(ll):
    """Collapse duplicate line-list rows.

    Two rows are the same record when they share a blocking key AND agree on
    every column where both are non-blank AND have at least 6 columns in common.
    The merged record takes the first non-blank value of each column.
    """
    ll = ll.copy().reset_index(drop=True)
    for c in [c for c in ll.columns if c.startswith("date_")]:
        ll[c] = pd.to_datetime(ll[c], errors="coerce")
    parent = list(range(len(ll)))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    vals = ll.astype(object).where(ll.notna(), None).values

    def compatible(i, j):
        n_both = 0
        for a, b in zip(vals[i], vals[j]):
            if a is None or b is None:
                continue
            if a != b:
                return False
            n_both += 1
        return n_both >= 6

    keysets = [
        ["id"],
        ["case_name", "ward"],
        ["ward", "case_type", "age", "sex", "date_onset", "date_reporting"],
        ["ward", "case_type", "age", "sex", "date_onset", "date_test"],
        ["ward", "case_type", "age", "date_reporting", "date_test", "date_outcome"],
        ["ward", "case_type", "sex", "date_onset", "date_test", "date_outcome"],
        ["ward", "case_type", "age", "sex", "date_reporting", "date_test"],
    ]
    for ks in keysets:
        for _, g in ll.dropna(subset=ks).groupby(ks, sort=False):
            if len(g) < 2:
                continue
            for i, j in itertools.combinations(list(g.index), 2):
                if find(i) != find(j) and compatible(i, j):
                    parent[find(j)] = find(i)
    ll["_grp"] = [find(i) for i in range(len(ll))]
    co = ll.groupby("_grp", sort=False).first()
    co["age"] = pd.to_numeric(co["age"])
    return co


def iso(d):
    return pd.Timestamp(d).strftime("%Y-%m-%d")


def num(x, ndigits=None):
    """JSON-safe number."""
    if x is None or (isinstance(x, float) and (math.isnan(x) or math.isinf(x))):
        return None
    if ndigits is None:
        return int(x)
    return round(float(x), ndigits)


def week_start(s):
    return s.dt.to_period("W-SUN").dt.start_time


REQUIRED = {
    "linelist": ["id", "case_name", "case_type", "sex", "age", "ward", "date_onset", "date_reporting", "date_test",
                 "date_admission", "hospital", "outcome", "date_outcome"],
    "contacts": ["from", "to", "ward", "date_first_contact", "date_last_contact", "was_case", "status"],
    "vaccinations": ["date", "ward", "doses"],
    "serosurvey": ["contact_name", "named_by", "result"],
    "alerts": ["date", "health_zone", "ward", "alerts", "investigated", "validated"],
    "facilities": ["hospital", "type", "beds"],
    "population": ["ward", "age_group", "population"],
}
CASE_TYPES = {"Confirmed case", "Suspected case", "Not a case"}


def find_workbook(path):
    if os.path.isdir(path):
        files = sorted(f for f in glob.glob(os.path.join(path, "*.xlsx")) if not os.path.basename(f).startswith("~$"))
        if len(files) != 1:
            sys.exit(f"Expected exactly one .xlsx file in {path}, found {len(files)}. Pass the workbook file itself.")
        return files[0]
    if not os.path.isfile(path):
        sys.exit(f"Workbook not found: {path}")
    return path


def compute(workbook, cut_off=None, period_days=7):
    files = [find_workbook(workbook)]
    P = pd.read_excel(files[0], sheet_name=None, dtype=object)
    problems = []
    for sheet, cols in REQUIRED.items():
        if sheet not in P:
            problems.append(f"sheet '{sheet}' is missing")
            continue
        gone = [c for c in cols if c not in P[sheet].columns]
        if gone:
            problems.append(f"sheet '{sheet}' lacks column(s): {', '.join(gone)}")
    if problems:
        sys.exit("This workbook is not in the expected processed format: " + "; ".join(problems)
                 + ". Stop and tell the user; do not work around it.")
    odd = sorted(set(P["linelist"]["case_type"].dropna().astype(str)) - CASE_TYPES)
    if odd:
        sys.exit(f"Unexpected case_type value(s) in the line list: {odd}. Expected {sorted(CASE_TYPES)}. Stop and tell the user.")
    if period_days < 1:
        sys.exit("--period-days must be at least 1")

    rows_read = len(P["linelist"])
    co = dedup_linelist(P["linelist"])

    al = P["alerts"].copy()
    al["date"] = pd.to_datetime(al["date"])
    for c in ["alerts", "investigated", "validated"]:
        al[c] = pd.to_numeric(al[c])
    vx = P["vaccinations"].copy()
    vx["date"] = pd.to_datetime(vx["date"])
    vx["doses"] = pd.to_numeric(vx["doses"])
    pop = P["population"].copy()
    pop["population"] = pd.to_numeric(pop["population"])
    fac = P["facilities"].copy()
    fac["beds"] = pd.to_numeric(fac["beds"])
    ct = P["contacts"].copy()
    for c in ["date_first_contact", "date_last_contact"]:
        ct[c] = pd.to_datetime(ct[c])
    sero = P["serosurvey"].copy()

    latest = max(co["date_reporting"].max(), al["date"].max())
    end = pd.Timestamp(cut_off) if cut_off else latest
    if end < latest:
        sys.exit(f"--cut-off {iso(end)} is earlier than the latest date in the data ({iso(latest)}). This script reports on "
                 "the whole extract and cannot rebuild an earlier position. Omit --cut-off, or tell the user.")
    p_from = end - pd.Timedelta(days=period_days - 1)
    q_to = p_from - pd.Timedelta(days=1)
    q_from = q_to - pd.Timedelta(days=period_days - 1)
    period = {"from": iso(p_from), "to": iso(end)}
    previous = {"from": iso(q_from), "to": iso(q_to)}

    def in_p(s):
        return (s >= p_from) & (s <= end)

    def in_q(s):
        return (s >= q_from) & (s <= q_to)

    conf = co[co.case_type == "Confirmed case"]
    susp = co[co.case_type == "Suspected case"]
    nac = co[co.case_type == "Not a case"]
    nro = co[co.case_type != "Not a case"]          # not ruled out
    total_pop = int(pop.population.sum())
    wpop = pop.groupby("ward").population.sum()
    ward_zone = al.drop_duplicates("ward").set_index("ward").health_zone
    wards = sorted(wpop.index)

    ind = {}

    def add(iid, name, value, fmt, definition, caveats=(), basis=None, cumulative=False, **extra):
        e = {"name": name, "value": value, "format": fmt}
        e.update({k: v for k, v in extra.items() if v is not None})
        if "previous" in e and e["previous"] is not None and e["previous"] >= 10:
            e["change_pct"] = round(100.0 * (value - e["previous"]) / e["previous"], 1)
        if cumulative:
            e["period"] = {"to": iso(end), "date_basis": "cumulative"}
        elif basis:
            e["period"] = {"from": iso(p_from), "to": iso(end), "date_basis": basis}
        e["definition"] = definition
        e["caveats"] = list(caveats)
        e.setdefault("provisional", False)
        ind[iid] = e

    # ---- Cases
    n_conf = len(conf)
    c2, c2q = int(in_p(conf.date_reporting).sum()), int(in_q(conf.date_reporting).sum())
    no_rep = int(conf.date_reporting.isna().sum())
    add("C1", "Confirmed cases, cumulative", n_conf, "int", "Records classified as Confirmed case (tested positive), after removing duplicate records.", cumulative=True)
    add("C2", "Confirmed cases, period", c2, "int", "Confirmed cases with a reporting date in the period.",
        [f"{no_rep:,} confirmed cases have no reporting date and are not counted in any period.",
         "Cases reported in the last days of the period and still awaiting a test are not yet included."],
        basis="reporting", previous=c2q, provisional=True)
    add("C3", "Suspected cases awaiting test", len(susp), "int", "Records classified as Suspected case: validated alerts not yet tested.",
        ["These are recent reports awaiting a test result, not a backlog."], cumulative=True)
    add("C4", "Ruled out", len(nac), "int", "Records classified as Not a case (tested negative).", ["Other illnesses that met the alert definition. Context only."], cumulative=True)
    add("C5", "Cumulative incidence per 100,000", num(1e5 * n_conf / total_pop, 0), "int", "Confirmed cases divided by population, times 100,000.", cumulative=True, numerator=n_conf, denominator=total_pop)
    add("C6", "Period incidence per 100,000", num(1e5 * c2 / total_pop, 0), "int", "Confirmed cases reported in the period divided by population, times 100,000.", basis="reporting", numerator=c2, denominator=total_pop)
    add("C7", "Wards with confirmed cases", int(conf.ward.nunique()), "int", "Wards with at least one confirmed case.", cumulative=True, denominator=len(wards),
        period_value=int(conf[in_p(conf.date_reporting)].ward.nunique()))
    # doubling time: 14-day window ending before the incomplete period
    w_to = end - pd.Timedelta(days=PROVISIONAL_ONSET_DAYS + 2)
    w_from = w_to - pd.Timedelta(days=13)
    daily_onset = conf.date_onset.value_counts().sort_index()
    y = daily_onset.reindex(pd.date_range(w_from, w_to), fill_value=0)
    if (y > 0).all():
        slope = np.polyfit(np.arange(len(y)), np.log(y.values.astype(float)), 1)[0]
        dbl = math.log(2) / slope if slope > 0 else None
        add("C9", "Doubling time of confirmed cases, days", num(dbl, 1) if dbl else None, "dec1",
            "ln 2 divided by the slope of log daily confirmed cases by onset date, over a 14-day window that ends before the incomplete period.",
            ["Descriptive. Not a reproduction number."], window={"from": iso(w_from), "to": iso(w_to)})

    # ---- Person
    cage = conf.assign(ag=pd.cut(conf.age, bins=AGE_BINS, labels=AGE_LABELS, right=False))
    apop = pop.groupby("age_group").population.sum()
    add("P3", "Median age of confirmed cases, years", num(conf.age.median(), 0), "int", "Median age of confirmed cases with age recorded.",
        cumulative=True, q1=num(conf.age.quantile(.25), 0), q3=num(conf.age.quantile(.75), 0))

    # ---- Severity
    dth = nro[nro.outcome == "died"]
    adm = nro[nro.hospital.notna()]
    add("S1", "Deaths, cumulative", len(dth), "int", "Deaths among confirmed and suspected cases.",
        [f"{int((dth.case_type == 'Confirmed case').sum())} confirmed and {int((dth.case_type == 'Suspected case').sum())} suspected."], cumulative=True)
    add("S2", "Deaths, period", int(in_p(dth.date_outcome).sum()), "int", "Deaths among confirmed and suspected cases with a date of death in the period.",
        [f"{int(dth.date_outcome.isna().sum())} deaths have no date and are not counted in any period."], basis="outcome", previous=int(in_q(dth.date_outcome).sum()))
    add("S3", "Hospital admissions, cumulative", len(adm), "int", "Confirmed and suspected cases with a hospital recorded.", cumulative=True)
    add("S4", "Hospital admissions, period", int(in_p(adm.date_admission).sum()), "int", "Admissions among confirmed and suspected cases with an admission date in the period.",
        [f"{int(adm.date_admission.isna().sum())} admissions have no date and are not counted in any period."], basis="admission", previous=int(in_q(adm.date_admission).sum()))
    conf_adm = int(conf.hospital.notna().sum())
    conf_died = int((conf.outcome == "died").sum())
    conf_resolved = int(conf.outcome.notna().sum())
    add("S5", "Share of confirmed cases admitted", num(100 * conf_adm / n_conf, 1), "pct", "Confirmed cases with a hospital recorded, divided by confirmed cases.", cumulative=True, numerator=conf_adm, denominator=n_conf)
    pend = round(100 * (1 - conf_resolved / n_conf))
    add("S6", "Fatality among all confirmed cases", num(100 * conf_died / n_conf, 1), "pct", "Deaths among confirmed cases divided by all confirmed cases.",
        [f"Understates fatality: {pend}% of confirmed cases have no outcome recorded yet."], cumulative=True, numerator=conf_died, denominator=n_conf)
    add("S7", "Fatality among confirmed cases with a known outcome", num(100 * conf_died / conf_resolved, 1), "pct", "Deaths among confirmed cases divided by confirmed cases with an outcome recorded.",
        ["Biased by the timing of outcomes. Read together with the all-confirmed figure."], cumulative=True, numerator=conf_died, denominator=conf_resolved)
    cur = co[co.hospital.notna() & co.outcome.isna() & co.date_outcome.isna()]
    beds = int(fac.beds.sum())
    bed_caveat = "Rough estimate from the line list: patients with a hospital recorded and no outcome. Check against bed returns."
    add("S8", "Estimated patients in hospital", len(cur), "int", "Records with a hospital recorded and no outcome or outcome date, any classification.", [bed_caveat], cumulative=True, provisional=True)
    add("S9", "Estimated use of outbreak beds", num(100 * len(cur) / beds, 0), "pct", "Estimated patients in hospital divided by outbreak beds.", [bed_caveat], cumulative=True, numerator=len(cur), denominator=beds, provisional=True)

    # ---- Surveillance and laboratory
    tot = al[["alerts", "investigated", "validated"]].sum()
    alp, alq = al[in_p(al.date)], al[in_q(al.date)]
    add("V1", "Alerts raised, cumulative", int(tot.alerts), "int", "All alerts raised by the surveillance system.", ["Includes other illnesses with similar symptoms."], cumulative=True)
    add("V1p", "Alerts raised, period", int(alp.alerts.sum()), "int", "Alerts raised in the period.", ["Includes other illnesses with similar symptoms."], basis="alert", previous=int(alq.alerts.sum()))
    add("V2", "Alerts investigated", num(100 * tot.investigated / tot.alerts, 1), "pct", "Investigated alerts divided by alerts raised.", cumulative=True, numerator=int(tot.investigated), denominator=int(tot.alerts))
    add("V3", "Investigated alerts validated", num(100 * tot.validated / tot.investigated, 1), "pct", "Validated alerts divided by investigated alerts.", ["Rises as true cases make up more of the alerts."], cumulative=True, numerator=int(tot.validated), denominator=int(tot.investigated))
    add("V4c", "Validated alerts, cumulative", int(tot.validated), "int", "Alerts that passed validation.", cumulative=True)
    add("V4", "Validated alerts, period", int(alp.validated.sum()), "int", "Validated alerts in the period.", ["The timeliest signal: alerts are counted on the day they are raised."], basis="alert", previous=int(alq.validated.sum()))
    wal = al.groupby("ward")[["alerts", "investigated", "validated"]].sum()
    inv_rate = 100 * wal.investigated / wal.alerts
    below = sorted(inv_rate[inv_rate < INVESTIGATION_TARGET].index)
    add("V5", "Wards investigating under 90% of alerts", len(below), "int", "Wards where investigated alerts divided by alerts raised is under 90%.", ["90% is our threshold; no official target was given."], cumulative=True, denominator=len(wards), wards=below)
    tested = co[co.date_test.notna()]
    add("V6", "Tests done", len(tested), "int", "Records with a test date.", cumulative=True)
    add("V7", "Test positivity, cumulative", num(100 * n_conf / (n_conf + len(nac)), 1), "pct", "Confirmed divided by confirmed plus ruled out.", cumulative=True, numerator=n_conf, denominator=n_conf + len(nac))
    tp = tested[in_p(tested.date_test)]
    tp_pos = int((tp.case_type == "Confirmed case").sum())
    add("V7p", "Test positivity, period", num(100 * tp_pos / len(tp), 1), "pct", "Confirmed divided by all tests with a test date in the period.", basis="test", numerator=tp_pos, denominator=len(tp))
    d1 = (conf.date_reporting - conf.date_onset).dt.days.dropna()
    add("V9", "Onset to reporting, median days", num(d1.median(), 0), "int", "Median days from symptom onset to reporting, confirmed cases.", ["Shorter than the truth for recent cases, because slow reports have not arrived yet."], cumulative=True, q1=num(d1.quantile(.25), 0), q3=num(d1.quantile(.75), 0))
    d2 = (tested.date_test - tested.date_reporting).dt.days.dropna()
    add("V10", "Reporting to test, median days", num(d2.median(), 0), "int", "Median days from reporting to test, all tested records.", cumulative=True, q1=num(d2.quantile(.25), 0), q3=num(d2.quantile(.75), 0))

    # ---- Vaccination
    doses = int(vx.doses.sum())
    daily_doses = vx.groupby("date").doses.sum()
    add("X1", "Vaccine doses given, cumulative", doses, "int", "Sum of doses in the vaccination register.", cumulative=True, since=iso(vx.date.min()))
    add("X2", "Vaccine doses given, period", int(vx[in_p(vx.date)].doses.sum()), "int", "Doses given in the period.", basis="vaccination", previous=int(vx[in_q(vx.date)].doses.sum()))
    add("X2d", "Vaccine doses per day", num(daily_doses.mean(), 0), "int", "Mean doses per day since the campaign began.", cumulative=True)
    add("X3", "Vaccination coverage", num(100 * doses / total_pop, 1), "pct", "Doses given divided by total population.", ["Assumes one dose per person and the whole population eligible."], cumulative=True, numerator=doses, denominator=total_pop)
    add("X6", "Days to cover the whole population at the current rate", num((total_pop - doses) / daily_doses.mean(), 0), "int", "Population not yet vaccinated divided by mean daily doses.", ["Illustrative. Assumes supply does not change."], cumulative=True)

    # ---- Contact tracing
    n_ct = len(ct)
    days_since = (end - ct.date_last_contact.fillna(ct.date_first_contact)).dt.days
    active = int(((ct.status == "under_followup") & (days_since <= FOLLOW_UP_DAYS)).sum())
    lost = int((ct.status == "lost_to_followup").sum())
    became = int((ct.was_case == True).sum())  # noqa: E712
    add("T1", "Contacts listed", n_ct, "int", "Contacts recorded by the contact-tracing team.", cumulative=True)
    add("T2", "Contacts listed per confirmed case", num(n_ct / n_conf, 2), "dec2", "Contacts listed divided by confirmed cases.", cumulative=True, numerator=n_ct, denominator=n_conf)
    add("T3", "Contacts under active follow-up", active, "int", f"Contacts with status under follow-up whose last contact was within {FOLLOW_UP_DAYS} days of the cut-off.",
        [f"{FOLLOW_UP_DAYS} days is our choice. The register shows {int((ct.status == 'under_followup').sum()):,} as under follow-up because it does not close follow-up."], cumulative=True)
    add("T4", "Contacts lost to follow-up", num(100 * lost / n_ct, 1), "pct", "Contacts with status lost to follow-up divided by contacts listed.", cumulative=True, numerator=lost, denominator=n_ct)
    add("T5", "Contacts who became cases", num(100 * became / n_ct, 1), "pct", "Contacts later notified as cases divided by contacts listed.", ["Understates infection among contacts."], cumulative=True, numerator=became, denominator=n_ct)

    # ---- Context: serosurvey
    pos = sero[sero.result == "positive"]
    m = pos.merge(ct[["to", "from", "was_case"]], left_on=["contact_name", "named_by"], right_on=["to", "from"], how="left")
    never = int((m.was_case == False).sum())  # noqa: E712
    add("K1", "Contacts with antibodies", num(100 * len(pos) / len(sero), 1), "pct", "Serosurvey participants testing positive divided by participants.", ["Contacts of cases only; not a city-wide figure. Not adjusted for test accuracy."], cumulative=True, numerator=len(pos), denominator=len(sero))
    add("K2", "Antibody-positive contacts never notified as cases", num(100 * never / len(pos), 0), "pct", "Antibody-positive participants not recorded as cases, divided by antibody-positive participants.", ["Contacts of cases only; not a city-wide figure."], cumulative=True, numerator=never, denominator=len(pos))

    # ---- Series
    days = pd.date_range(min(co.date_onset.min(), al.date.min()), end)
    prov_from = end - pd.Timedelta(days=PROVISIONAL_ONSET_DAYS - 1)

    def daily(s):
        return s.value_counts().reindex(days, fill_value=0).astype(int)

    ald = al.groupby("date")[["alerts", "investigated", "validated"]].sum().reindex(days, fill_value=0)
    ser = pd.DataFrame({
        "confirmed_by_onset": daily(conf.date_onset),
        "suspected_by_onset": daily(susp.date_onset),
        "confirmed_by_reporting": daily(conf.date_reporting),
        "suspected_by_reporting": daily(susp.date_reporting),
        "ruled_out_by_reporting": daily(nac.date_reporting),
        "alerts": ald.alerts.astype(int),
        "investigated": ald.investigated.astype(int),
        "validated": ald.validated.astype(int),
        "doses": daily_doses.reindex(days, fill_value=0).astype(int),
        "deaths": daily(dth.date_outcome),
        "admissions": daily(adm.date_admission),
    }, index=days)
    awaiting_days = ser.index[ser.suspected_by_reporting > 0]
    rep_prov_from = awaiting_days.min() if len(awaiting_days) else end + pd.Timedelta(days=1)
    daily_rows = []
    for d, r in ser.iterrows():
        row = {"date": iso(d)}
        row.update({k: int(v) for k, v in r.items()})
        row["onset_provisional"] = bool(d >= prov_from)
        row["reporting_provisional"] = bool(d >= rep_prov_from)
        daily_rows.append(row)
    wk = ser.groupby(week_start(pd.Series(ser.index, index=ser.index))).sum()
    weekly_rows = []
    for w, r in wk.iterrows():
        w_end = w + pd.Timedelta(days=6)
        row = {"week_start": iso(w), "iso_week": int(w.isocalendar()[1]), "days_in_extract": int(min((end - w).days + 1, 7))}
        row.update({k: int(v) for k, v in r.items()})
        tested_w = row["confirmed_by_reporting"] + row["ruled_out_by_reporting"]
        row["positivity_by_reporting_pct"] = num(100 * row["confirmed_by_reporting"] / tested_w, 1) if tested_w else None
        row["onset_provisional"] = bool(w_end >= prov_from)
        row["reporting_provisional"] = bool(w_end >= rep_prov_from)
        row["partial_week"] = bool(w_end > end)
        weekly_rows.append(row)

    # ---- By ward and zone
    def by_ward_counts(df, mask=None):
        d = df if mask is None else df[mask]
        return d.groupby("ward").size().reindex(wards, fill_value=0)

    wd = pd.DataFrame({
        "health_zone": ward_zone.reindex(wards),
        "population": wpop.reindex(wards).astype(int),
        "confirmed": by_ward_counts(conf),
        "confirmed_period": by_ward_counts(conf, in_p(conf.date_reporting)),
        "confirmed_previous": by_ward_counts(conf, in_q(conf.date_reporting)),
        "suspected": by_ward_counts(susp),
        "admissions": by_ward_counts(adm),
        "deaths": by_ward_counts(dth),
        "alerts": wal.alerts.reindex(wards).astype(int),
        "investigated": wal.investigated.reindex(wards).astype(int),
        "validated": wal.validated.reindex(wards).astype(int),
        "doses": vx.groupby("ward").doses.sum().reindex(wards, fill_value=0).astype(int),
        "contacts": ct.groupby("ward").size().reindex(wards, fill_value=0),
    })

    def rates(t):
        t = t.copy()
        t["rate_per_100k"] = (1e5 * t.confirmed / t.population).round(0)
        t["period_rate_per_100k"] = (1e5 * t.confirmed_period / t.population).round(0)
        t["investigation_rate_pct"] = (100 * t.investigated / t.alerts).round(1)
        t["coverage_pct"] = (100 * t.doses / t.population).round(1)
        return t

    wdr = rates(wd)
    zdr = rates(wd.drop(columns="health_zone").groupby(wd.health_zone).sum())
    int_cols = [c for c in wd.columns if c != "health_zone"]

    def rows(t, key):
        out = []
        for name, r in t.iterrows():
            row = {key: name}
            if "health_zone" in t.columns:
                row["health_zone"] = r["health_zone"]
            row.update({c: int(r[c]) for c in int_cols})
            row.update({"rate_per_100k": int(r.rate_per_100k), "period_rate_per_100k": int(r.period_rate_per_100k),
                        "investigation_rate_pct": float(r.investigation_rate_pct), "coverage_pct": float(r.coverage_pct)})
            out.append(row)
        return out

    by_ward, by_zone = rows(wdr, "ward"), rows(zdr, "health_zone")
    cov = wdr.coverage_pct
    add("X4", "Vaccination coverage by ward, lowest and highest", num(cov.min(), 1), "pct", "Lowest and highest ward coverage.", cumulative=True,
        lowest={"ward": cov.idxmin(), "value": float(cov.min())}, highest={"ward": cov.idxmax(), "value": float(cov.max())})
    third = len(wards) // 3
    hi_inc = set(wdr.rate_per_100k.sort_values(ascending=False).index[:third])
    lo_cov = set(cov.sort_values().index[:third])
    add("X5", "Wards with high incidence and low coverage", len(hi_inc & lo_cov), "int", "Wards in the top third for cumulative incidence and the bottom third for vaccination coverage.", ["The thresholds are ours."], cumulative=True, wards=sorted(hi_inc & lo_cov))

    # ---- By age group and sex (city-wide only)
    by_age = []
    for g in AGE_LABELS:
        sub = cage[cage.ag == g]
        n, p = len(sub), int(apop.get(g, 0))
        adm_n = int(sub.hospital.notna().sum())
        by_age.append({"age_group": g, "confirmed": n, "population": p, "rate_per_100k": num(1e5 * n / p, 0) if p else None,
                       "admitted": adm_n, "admitted_pct": num(100 * adm_n / n, 1) if n else None, "deaths": int((sub.outcome == "died").sum())})
    unk = cage[cage.ag.isna()]
    by_age.append({"age_group": "Unknown", "confirmed": len(unk), "population": None, "rate_per_100k": None,
                   "admitted": int(unk.hospital.notna().sum()), "admitted_pct": None, "deaths": int((unk.outcome == "died").sum())})
    by_sex = [{"sex": lab, "confirmed": int(n)} for lab, n in [("Female", (conf.sex == "f").sum()), ("Male", (conf.sex == "m").sum()), ("Unknown", conf.sex.isna().sum())]]

    # ---- Hospitals: referral hospital against all others
    occ = fac.set_index("hospital")[["type", "beds"]].assign(estimated_patients=cur.groupby("hospital").size()).fillna({"estimated_patients": 0})
    hospitals = []
    for label, sub in [("Referral hospital", occ[occ.type.astype(str).str.lower().str.contains("referral")]), ("All other hospitals", occ[~occ.type.astype(str).str.lower().str.contains("referral")]), ("All hospitals", occ)]:
        b, e = int(sub.beds.sum()), int(sub.estimated_patients.sum())
        hospitals.append({"group": label, "hospitals": int(len(sub)), "beds": b, "estimated_patients": e, "use_pct": num(100 * e / b, 0) if b else None})

    # ---- Surveillance funnel
    funnel = [
        {"stage": "Alerts raised", "cumulative": int(tot.alerts), "period": int(alp.alerts.sum())},
        {"stage": "Investigated", "cumulative": int(tot.investigated), "period": int(alp.investigated.sum())},
        {"stage": "Validated", "cumulative": int(tot.validated), "period": int(alp.validated.sum())},
        {"stage": "In the line list", "cumulative": len(co), "period": int(in_p(co.date_reporting).sum())},
        {"stage": "Tested", "cumulative": len(tested), "period": len(tp)},
        {"stage": "Confirmed", "cumulative": n_conf, "period": c2},
    ]
    contacts_status = [{"status": s, "contacts": int(n)} for s, n in ct.status.value_counts().sort_index().items()]

    completeness = {c: num(100 * co[c].notna().mean(), 1) for c in ["date_onset", "date_reporting", "age", "sex"]}
    meta = {
        "schema_version": SCHEMA_VERSION,
        "source_file": os.path.basename(files[0]),
        "cut_off": iso(end),
        "period": period,
        "previous_period": previous,
        "rows_read": rows_read,
        "records_after_deduplication": len(co),
        "duplicate_rows_removed": rows_read - len(co),
        "population": total_pop,
        "wards": len(wards),
        "health_zones": int(ward_zone.nunique()),
        "onset_provisional_from": iso(prov_from),
        "reporting_provisional_from": iso(rep_prov_from),
        "vaccination_start": iso(vx.date.min()),
        "completeness_pct": completeness,
        "confirmed_without_onset_date": int(conf.date_onset.isna().sum()),
        "parameters": {"period_days": period_days, "provisional_onset_days": PROVISIONAL_ONSET_DAYS, "follow_up_days": FOLLOW_UP_DAYS, "investigation_target_pct": INVESTIGATION_TARGET},
    }
    return {"meta": meta, "indicators": ind, "series": {"daily": daily_rows, "weekly": weekly_rows},
            "by_ward": by_ward, "by_zone": by_zone, "by_age_group": by_age, "by_sex": by_sex,
            "hospitals": hospitals, "funnel": funnel, "contacts_by_status": contacts_status, "external_estimates": []}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--workbook", required=True, help="processed workbook (.xlsx), or a folder holding exactly one")
    ap.add_argument("--out", required=True, help="where to write indicators.json")
    ap.add_argument("--cut-off", help="YYYY-MM-DD; default is the latest date in the data")
    ap.add_argument("--period-days", type=int, default=7)
    a = ap.parse_args()
    result = compute(a.workbook, a.cut_off, a.period_days)
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=1, ensure_ascii=False)
        f.write("\n")
    m = result["meta"]
    print(f"Read {m['rows_read']:,} line-list rows; {m['records_after_deduplication']:,} records after removing {m['duplicate_rows_removed']:,} duplicate rows.")
    print(f"Cut-off {m['cut_off']}; period {m['period']['from']} to {m['period']['to']}; previous period {m['previous_period']['from']} to {m['previous_period']['to']}.")
    print(f"Wrote {a.out}")


if __name__ == "__main__":
    main()
