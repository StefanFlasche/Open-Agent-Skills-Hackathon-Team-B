#!/usr/bin/env python3
"""Profile the Scenario B outbreak workbook and print every figure quoted in the wiki.

Usage (from the Documentation folder of the hackathon repository):

    python3 -I _tools/profile_data.py ../data-scenario-B > _tools/profile_output.txt

Reads processed/outbreak_data_processed_2026-04-29.xlsx (and the raw workbook, if
present, for the raw-vs-processed comparison). Requires pandas and openpyxl.
Nothing is written to the data folder.

The script is deliberately a flat, print-heavy profiling script rather than a
library: it exists so that the numbers in the Data pages of the wiki can be
regenerated and checked. Section banners in the output match wiki page names.
"""
import itertools
import os
import sys
import warnings

import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")
pd.set_option("display.width", 280)
pd.set_option("display.max_columns", 60)
pd.set_option("display.max_colwidth", 60)
pd.set_option("display.max_rows", 500)

EXTRACT_END = pd.Timestamp("2026-04-28")  # last day covered by the extract


def wk(s):
    """Monday-start week (ISO week) containing each date."""
    return s.dt.to_period("W-SUN").dt.start_time


def load(data_dir):
    proc = pd.read_excel(os.path.join(data_dir, "processed", "outbreak_data_processed_2026-04-29.xlsx"), sheet_name=None, dtype=object)
    raw_path = os.path.join(data_dir, "raw", "outbreak_data_2026-04-29.xlsx")
    raw = pd.read_excel(raw_path, sheet_name=None, dtype=object) if os.path.exists(raw_path) else None
    return proc, raw


def dedup_linelist(ll):
    """Collapse duplicate line-list rows.

    Duplicates in the extract are copies of a record in which different cells
    were blanked, so exact matching misses most of them. Two rows are treated
    as the same record when they share a blocking key (below) AND agree on
    every column where both are non-blank AND have at least 6 columns in common.
    The merged record takes the first non-blank value of each column.
    """
    ll = ll.copy()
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
    ll = ll.reset_index(drop=True)
    for ks in keysets:
        merged = 0
        for _, g in ll.dropna(subset=ks).groupby(ks, sort=False):
            if len(g) < 2:
                continue
            for i, j in itertools.combinations(list(g.index), 2):
                if find(i) != find(j) and compatible(i, j):
                    parent[find(j)] = find(i)
                    merged += 1
        print(f"  blocking key {ks}: merged {merged}")
    ll["grp"] = [find(i) for i in range(len(ll))]
    co = ll.groupby("grp", sort=False).first()
    co["age"] = pd.to_numeric(co["age"])
    return co


def section_quality(P, R, co):
    ll = P["linelist"]
    print("rows in processed line list:", len(ll), "| exact duplicate rows:", ll.duplicated().sum())
    print("records after de-duplication:", len(co))
    print(co.case_type.value_counts().to_string())
    print("deaths among alerts not ruled out:", ((co.outcome == "died") & (co.case_type != "Not a case")).sum())
    print("briefing says: 51,673 records; 8,642 confirmed; 41,103 ruled out; 1,928 suspected; 122 deaths")
    print("\nmissing values, processed line list (before / after de-duplication):")
    print(pd.DataFrame({"rows_missing": ll.isna().sum(), "rows_pct": (ll.isna().mean() * 100).round(2), "dedup_missing": co.isna().sum(), "dedup_pct": (co.isna().mean() * 100).round(2)}).to_string())
    names = co.case_name.dropna()
    print("names shared by more than one de-duplicated record:", (names.value_counts() > 1).sum())
    if R is None:
        return
    rl = R["linelist"]
    print("\nraw vs processed: cells that differ (blanks are in the same cells):")
    for c in ll.columns:
        a, b = ll[c], rl[c]
        if c.startswith("date_"):
            a, b = pd.to_datetime(a, errors="coerce"), pd.to_datetime(b, errors="coerce")
            diff = (a != b) & ~(a.isna() & b.isna())
        else:
            diff = (a.astype(str) != b.astype(str)) & ~(a.isna() & b.isna())
        print(f"  {c}: {int(diff.sum())}")
    for c in ["case_type", "sex", "ward", "outcome"]:
        d = (ll[c].astype(str) != rl[c].astype(str)) & ll[c].notna()
        print(f"  raw variants of {c}:", rl.loc[d, c].map(repr).value_counts().to_dict())
    for sh in P:
        if sh != "linelist":
            print(f"  sheet {sh}: identical in raw and processed = {P[sh].equals(R[sh])}")


def section_linelist(P, co):
    pop = P["population"].copy(); pop["population"] = pd.to_numeric(pop.population)
    wpop = pop.groupby("ward").population.sum()
    end = EXTRACT_END
    conf = co[co.case_type=="Confirmed case"]; sus = co[co.case_type=="Suspected case"]; nac = co[co.case_type=="Not a case"]
    print("### case_type vs date_test blank"); print(pd.crosstab(co.case_type, co.date_test.isna()).to_string())
    print("\n### date logic (all dedup rows): count of violations")
    def viol(a, b, df=co): 
        m = df[a].notna() & df[b].notna(); return int((df.loc[m, a] > df.loc[m, b]).sum()), int(m.sum())
    for a, b in [("date_onset","date_reporting"),("date_reporting","date_test"),("date_onset","date_test"),("date_onset","date_admission"),("date_onset","date_outcome"),("date_admission","date_outcome"),("date_first_contact","date_last_contact"),("date_last_contact","date_onset"),("date_first_contact","date_onset"),("date_reporting","date_outcome"),("date_vaccination","date_onset")]:
        print(f"  {a} > {b}: {viol(a,b)}")
    print("\n### onset range by type"); print(co.groupby("case_type").date_onset.agg(["min","max"]).to_string())
    print("first confirmed:"); print(conf.sort_values("date_onset").head(5)[["ward","date_onset","date_reporting","date_test"]].to_string(index=False))
    # weekly
    def wk(s): return s.dt.to_period("W-SUN").dt.start_time
    print("\n### weekly (Mon-start) by ONSET date: confirmed / suspected / not a case")
    t = co.assign(week=wk(co.date_onset)).pivot_table(index="week", columns="case_type", values="ward", aggfunc="count", fill_value=0); print(t.to_string())
    print("\n### weekly by REPORTING date"); t = co.assign(week=wk(co.date_reporting)).pivot_table(index="week", columns="case_type", values="ward", aggfunc="count", fill_value=0)
    t["positivity_%"] = (100*t["Confirmed case"]/(t["Confirmed case"]+t["Not a case"])).round(1); print(t.to_string())
    print("\n### weekly by TEST date"); t = co.assign(week=wk(co.date_test)).pivot_table(index="week", columns="case_type", values="ward", aggfunc="count", fill_value=0)
    t["positivity_%"] = (100*t["Confirmed case"]/(t["Confirmed case"]+t["Not a case"])).round(1); print(t.to_string())
    print("\n### daily confirmed by onset (last 21 days) + by reporting")
    d = pd.DataFrame({"onset": conf.date_onset.value_counts(), "reporting": conf.date_reporting.value_counts(), "test": conf.date_test.value_counts(), "susp_onset": sus.date_onset.value_counts(), "susp_reporting": sus.date_reporting.value_counts()}).fillna(0).astype(int).sort_index(); print(d.to_string())
    print("\n### 7-day windows (confirmed by reporting date)")
    for lab, col in [("reporting", "date_reporting"), ("onset","date_onset"), ("test","date_test")]:
        l7 = ((conf[col] > end - pd.Timedelta(days=7)) & (conf[col] <= end)).sum(); p7 = ((conf[col] > end - pd.Timedelta(days=14)) & (conf[col] <= end - pd.Timedelta(days=7))).sum()
        print(f"  by {lab}: last7={l7} prev7={p7} change={100*(l7-p7)/p7:.1f}%")
    dth = co[(co.outcome=="died") & (co.case_type!="Not a case")]
    l7 = ((dth.date_outcome > end - pd.Timedelta(days=7))).sum(); p7 = ((dth.date_outcome > end - pd.Timedelta(days=14)) & (dth.date_outcome <= end - pd.Timedelta(days=7))).sum(); print(f"  deaths (by date_outcome): last7={l7} prev7={p7}")
    print("\n### by health zone / ward")
    z = co.groupby(["health_zone","ward"]).agg(records=("ward","size"), confirmed=("case_type", lambda s: (s=="Confirmed case").sum()), suspected=("case_type", lambda s: (s=="Suspected case").sum()), not_case=("case_type", lambda s: (s=="Not a case").sum())).reset_index()
    z["deaths_conf_susp"] = z.ward.map(dth.groupby("ward").size()).fillna(0).astype(int)
    z["deaths_conf"] = z.ward.map(conf[conf.outcome=="died"].groupby("ward").size()).fillna(0).astype(int)
    z["pop"] = z.ward.map(wpop); z["conf_per_100k"] = (1e5*z.confirmed/z["pop"]).round(0)
    z["first_conf_onset"] = z.ward.map(conf.groupby("ward").date_onset.min()).dt.date
    c7 = conf[conf.date_reporting > end - pd.Timedelta(days=7)].groupby("ward").size(); p7 = conf[(conf.date_reporting > end - pd.Timedelta(days=14)) & (conf.date_reporting <= end - pd.Timedelta(days=7))].groupby("ward").size()
    z["conf_last7"] = z.ward.map(c7).fillna(0).astype(int); z["conf_prev7"] = z.ward.map(p7).fillna(0).astype(int)
    z["positivity_%"] = (100*z.confirmed/(z.confirmed+z.not_case)).round(1)
    print(z.sort_values("confirmed", ascending=False).to_string())
    hz = z.groupby("health_zone")[["records","confirmed","suspected","not_case","deaths_conf_susp","deaths_conf","pop","conf_last7","conf_prev7"]].sum(); hz["conf_per_100k"] = (1e5*hz.confirmed/hz["pop"]).round(0); print(hz.to_string())
    print("TOTAL", z[["records","confirmed","suspected","not_case","deaths_conf_susp","deaths_conf","pop","conf_last7","conf_prev7"]].sum().to_dict())
    print("\n### age/sex of confirmed")
    bins = [0,5,15,65,200]; labs = ["0-4","5-14","15-64","65+"]
    conf = conf.assign(ag=pd.cut(conf.age, bins=bins, labels=labs, right=False))
    apop = pop.groupby("age_group").population.sum()
    a = conf.groupby("ag", observed=False).agg(confirmed=("ag","size"), deaths=("outcome", lambda s: (s=="died").sum()), admitted=("date_admission", lambda s: s.notna().sum()), recovered=("outcome", lambda s: (s=="recovered").sum()))
    a["pop"] = a.index.map(apop).astype(float); a["per_100k"] = (1e5*a.confirmed/a["pop"]).round(0); a["cfr_%"] = (100*a.deaths/a.confirmed).round(2); a["cfr_resolved_%"] = (100*a.deaths/(a.deaths+a.recovered)).round(2); a["hosp_%"] = (100*a.admitted/a.confirmed).round(1); print(a.to_string())
    print("age missing among confirmed:", conf.age.isna().sum(), "; age stats:", conf.age.describe().round(1).to_dict())
    print("sex:", conf.sex.value_counts(dropna=False).to_dict())
    print(pd.crosstab(conf.ag, conf.sex.fillna("NA")).to_string())
    fine = pd.cut(conf.age, bins=[0,5,10,15,20,30,40,50,60,70,80,200], right=False); print(pd.DataFrame({"confirmed": conf.groupby(fine, observed=False).size(), "deaths": conf[conf.outcome=="died"].groupby(fine, observed=False).size()}).to_string())
    print("\n### severity (confirmed)")
    print("confirmed", len(conf), "deaths", (conf.outcome=="died").sum(), "recovered", (conf.outcome=="recovered").sum(), "pending/blank", conf.outcome.isna().sum())
    print("naive CFR %", round(100*(conf.outcome=="died").mean(),2), "resolved CFR %", round(100*(conf.outcome=="died").sum()/conf.outcome.notna().sum(),2))
    print("admitted (date_admission notna)", conf.date_admission.notna().sum(), "hospital notna", conf.hospital.notna().sum(), "either", (conf.date_admission.notna()|conf.hospital.notna()).sum())
    print("all types admitted:", co.groupby("case_type").apply(lambda g: pd.Series({"adm_date": g.date_admission.notna().sum(), "hospital": g.hospital.notna().sum(), "either": (g.date_admission.notna()|g.hospital.notna()).sum(), "died": (g.outcome=="died").sum()})).to_string())
    adm = co[co.date_admission.notna()|co.hospital.notna()]
    print("deaths among admitted vs not (confirmed):", pd.crosstab((conf.date_admission.notna()|conf.hospital.notna()), conf.outcome.fillna("NA")).to_string())
    print("sex CFR:", conf.groupby("sex").apply(lambda g: round(100*(g.outcome=="died").mean(),2)).to_dict())
    print("\n### delays (days) among confirmed: median [IQR] mean n")
    def dl(a, b, df=conf, lab=None):
        x = (df[b]-df[a]).dt.days.dropna(); print(f"  {lab or a+'->'+b}: median {x.median():.0f} [IQR {x.quantile(.25):.0f}-{x.quantile(.75):.0f}] mean {x.mean():.2f} p95 {x.quantile(.95):.0f} min {x.min():.0f} max {x.max():.0f} n={len(x)} neg={int((x<0).sum())}")
    dl("date_onset","date_reporting"); dl("date_reporting","date_test"); dl("date_onset","date_test"); dl("date_onset","date_admission"); dl("date_admission","date_outcome", conf[conf.outcome=="died"], "admission->death"); dl("date_onset","date_outcome", conf[conf.outcome=="died"], "onset->death"); dl("date_onset","date_outcome", conf[conf.outcome=="recovered"], "onset->recovery"); dl("date_admission","date_outcome", conf[conf.outcome=="recovered"], "admission->recovery(discharge)")
    dl("date_onset","date_reporting", co, "ALL onset->reporting"); dl("date_reporting","date_test", co, "ALL reporting->test")
    print("  onset->reporting by week of onset (confirmed):"); x = conf.assign(w=wk(conf.date_onset), d=(conf.date_reporting-conf.date_onset).dt.days).groupby("w").d.agg(["median","mean","count"]).round(2); print(x.to_string())
    print("  reporting->test by week of reporting (all tested):"); tt = co[co.date_test.notna()]; x = tt.assign(w=wk(tt.date_reporting), d=(tt.date_test-tt.date_reporting).dt.days).groupby("w").d.agg(["median","mean","count"]).round(2); print(x.to_string())
    print("  onset->reporting by health zone (confirmed):"); print(conf.assign(d=(conf.date_reporting-conf.date_onset).dt.days).groupby("health_zone").d.agg(["median","mean","count"]).round(2).to_string())
    print("  reporting->test by health zone (all tested):"); print(tt.assign(d=(tt.date_test-tt.date_reporting).dt.days).groupby("health_zone").d.agg(["median","mean","count"]).round(2).to_string())
    print("\n### suspected backlog"); print("suspected by reporting date:"); print(sus.date_reporting.value_counts().sort_index().tail(15).to_string()); print("by zone:", sus.health_zone.value_counts().to_dict())
    print(sus.groupby("ward").size().sort_values(ascending=False).head(10).to_string())
    print("\n### hospital occupancy at extract (admitted, no outcome recorded, not ruled out)")
    fac = P["facilities"].copy(); fac["beds"] = pd.to_numeric(fac.beds)
    cur = co[(co.date_admission.notna()|co.hospital.notna()) & co.outcome.isna() & co.date_outcome.isna()]
    print("currently admitted (all types):", len(cur), cur.case_type.value_counts().to_dict())
    occ = fac.set_index("hospital")[["type","beds"]].assign(current=cur.groupby("hospital").size()).fillna(0); occ["ever"] = co.groupby("hospital").size(); occ["occ_%"] = (100*occ.current/occ.beds).round(0); print(occ.sort_values("beds", ascending=False).to_string()); print("total current", occ.current.sum(), "beds", occ.beds.sum())
    print("admitted outside ward of residence:"); a2 = co[co.hospital.notna()].assign(hw=lambda d: d.hospital.str.replace(" Hospital","")); print(pd.crosstab(a2.hw==a2.ward, a2.hw=="Ilvelko").to_string())
    print("hospital present & date_admission missing:", (co.hospital.notna() & co.date_admission.isna()).sum(), "; date_admission present & hospital missing:", (co.hospital.isna() & co.date_admission.notna()).sum())
    print("\n### outcome blank patterns"); print(pd.crosstab(co.outcome.fillna("NA"), co.date_outcome.notna()).to_string())
    print("\n### vaccination in linelist"); print(pd.crosstab(co.case_type, co.vaccination_status.fillna("NA"), margins=True).to_string())
    print("status vs date:", pd.crosstab(co.vaccination_status.fillna("NA"), co.date_vaccination.notna()).to_string())
    v = co[co.date_vaccination.notna() & co.date_onset.notna()]; dd = (v.date_onset - v.date_vaccination).dt.days
    print("vaccinated before onset:", (dd>0).sum(), "same day", (dd==0).sum(), "after onset", (dd<0).sum(), ">=14d before onset", (dd>=14).sum())
    tn = co[co.case_type.isin(["Confirmed case","Not a case"]) & co.vaccination_status.notna() & co.date_onset.notna()].copy()
    tn["vax14"] = tn.date_vaccination.notna() & ((tn.date_onset - tn.date_vaccination).dt.days >= 14)
    tn["vax_any_before"] = tn.date_vaccination.notna() & ((tn.date_onset - tn.date_vaccination).dt.days > 0)
    for k in ["vax14","vax_any_before"]:
        ct = pd.crosstab(tn[k], tn.case_type); print(ct.to_string()); orr = (ct.loc[True,"Confirmed case"]*ct.loc[False,"Not a case"])/(ct.loc[False,"Confirmed case"]*ct.loc[True,"Not a case"]); print(f"  crude OR {orr:.3f} -> crude VE {100*(1-orr):.1f}% (unadjusted test-negative; illustrative only)")
    print("\n### source-contact fields in linelist"); sc = co[co.date_first_contact.notna()|co.date_last_contact.notna()]; print(len(sc), sc.case_type.value_counts().to_dict())
    x = (sc.date_onset - sc.date_last_contact).dt.days.dropna(); print("onset - last_contact:", x.describe().round(2).to_dict())
    x = (sc.date_onset - sc.date_first_contact).dt.days.dropna(); print("onset - first_contact:", x.describe().round(2).to_dict())
    x = (sc.date_last_contact - sc.date_first_contact).dt.days.dropna(); print("last - first:", x.describe().round(2).to_dict())


def section_other_sheets(P, co):
    raw_ll = P["linelist"]
    pop = P["population"].copy(); pop["population"] = pd.to_numeric(pop.population); wpop = pop.groupby("ward").population.sum()
    end = EXTRACT_END
    print("######## ALERTS")
    al = P["alerts"].copy(); al["date"] = pd.to_datetime(al.date)
    for c in ["alerts","investigated","validated"]: al[c] = pd.to_numeric(al[c])
    print("dates", al.date.min(), al.date.max(), al.date.nunique(), "wards", al.ward.nunique(), "rows per ward", al.groupby("ward").size().unique())
    print("totals", al[["alerts","investigated","validated"]].sum().to_dict())
    print("investigated>alerts:", (al.investigated>al.alerts).sum(), "validated>investigated:", (al.validated>al.investigated).sum())
    t = al[["alerts","investigated","validated"]].sum(); print(f"investigated/alerts {100*t.investigated/t.alerts:.1f}%  validated/investigated {100*t.validated/t.investigated:.1f}%")
    w = al.assign(week=wk(al.date)).groupby("week")[["alerts","investigated","validated"]].sum(); w["inv_%"] = (100*w.investigated/w.alerts).round(1); w["val_%"] = (100*w.validated/w.investigated).round(1); print(w.to_string())
    z = al.groupby(["health_zone","ward"])[["alerts","investigated","validated"]].sum().reset_index(); z["inv_%"] = (100*z.investigated/z.alerts).round(1); z["val_%"] = (100*z.validated/z.investigated).round(1); z["alerts_per_1k"] = (1e3*z.alerts/z.ward.map(wpop)).round(1)
    z["linelist_dedup"] = z.ward.map(co.groupby("ward").size()); z["linelist_rawrows"] = z.ward.map(raw_ll.groupby("ward").size()); z["ll/validated"] = (z.linelist_dedup/z.validated).round(3)
    l7 = al[al.date > end - pd.Timedelta(days=7)].groupby("ward")[["alerts","investigated"]].sum(); z["inv_%_last7"] = z.ward.map((100*l7.investigated/l7.alerts).round(1))
    print(z.sort_values("inv_%").to_string())
    hz = al.groupby("health_zone")[["alerts","investigated","validated"]].sum(); hz["inv_%"] = (100*hz.investigated/hz.alerts).round(1); hz["val_%"] = (100*hz.validated/hz.investigated).round(1); print(hz.to_string())
    print("linelist dedup total vs validated total:", len(co), t.validated)
    d = al.groupby("date")[["alerts","investigated","validated"]].sum(); d["inv_%"] = (100*d.investigated/d.alerts).round(1); print(d.tail(14).to_string())
    # linelist reporting date vs alert date: compare daily validated with linelist by onset / reporting
    cmp = pd.DataFrame({"validated": d.validated, "ll_by_reporting": co.date_reporting.value_counts(), "ll_by_onset": co.date_onset.value_counts()}).fillna(0).astype(int); print(cmp.iloc[::4].to_string()); print("corr validated~reporting", cmp.validated.corr(cmp.ll_by_reporting).round(3), "validated~onset", cmp.validated.corr(cmp.ll_by_onset).round(3))

    print("\n######## VACCINATIONS")
    v = P["vaccinations"].copy(); v["date"] = pd.to_datetime(v.date); v["doses"] = pd.to_numeric(v.doses)
    print("dates", v.date.min(), v.date.max(), v.date.nunique(), "wards", v.ward.nunique(), "total doses", v.doses.sum())
    dd = v.groupby("date").doses.sum(); print("daily total doses describe:", dd.describe().round(0).to_dict()); print(dd.to_string())
    print("wards vaccinating per day:"); print(v[v.doses>0].groupby("date").ward.nunique().to_string())
    vz = v.groupby(["health_zone","ward"]).agg(doses=("doses","sum"), first=("date", lambda s: s[v.loc[s.index,"doses"]>0].min()), days=("doses", lambda s: (s>0).sum())).reset_index(); vz["pop"] = vz.ward.map(wpop); vz["cov_%"] = (100*vz.doses/vz["pop"]).round(1)
    vz["first_conf_report"] = vz.ward.map(co[co.case_type=="Confirmed case"].groupby("ward").date_reporting.min())
    vz["ll_vaccinated"] = vz.ward.map(co[co.vaccination_status=="vaccinated"].groupby("ward").size())
    print(vz.sort_values("cov_%", ascending=False).to_string()); print("overall coverage %", round(100*v.doses.sum()/wpop.sum(),1))
    print(v.groupby("health_zone").doses.sum().to_frame().assign(pop=pop.merge(v[["ward","health_zone"]].drop_duplicates(), on="ward").groupby("health_zone").population.sum()).assign(cov=lambda d: (100*d.doses/d["pop"]).round(1)).to_string())
    print("weekly doses:", v.assign(w=wk(v.date)).groupby("w").doses.sum().to_dict())
    print("linelist vax date distribution weekly:", co.assign(w=wk(co.date_vaccination)).groupby("w").size().to_dict())

    print("\n######## CONTACTS")
    c = P["contacts"].copy()
    for k in ["date_first_contact","date_last_contact","date_vaccination"]: c[k] = pd.to_datetime(c[k])
    print("rows", len(c), "unique from", c["from"].nunique(), "unique to", c["to"].nunique(), "dup (from,to)", c.duplicated(["from","to"]).sum(), "dup to", c["to"].duplicated().sum())
    print("contacts per naming case:", c.groupby("from").size().describe().round(2).to_dict())
    print("status x was_case"); print(pd.crosstab(c.status, c.was_case, margins=True).to_string())
    print("sex", c.contact_sex.value_counts().to_dict(), "age", pd.to_numeric(c.contact_age).describe().round(1).to_dict())
    print("dates first", c.date_first_contact.min(), c.date_first_contact.max(), "last", c.date_last_contact.min(), c.date_last_contact.max(), "last missing", c.date_last_contact.isna().sum())
    print("last<first:", (c.date_last_contact < c.date_first_contact).sum(), "duration:", (c.date_last_contact - c.date_first_contact).dt.days.describe().round(2).to_dict())
    print("vaccinated contacts:", c.date_vaccination.notna().sum(), round(100*c.date_vaccination.notna().mean(),1), "%")
    print("by status vaccinated %:", c.groupby("status").apply(lambda g: round(100*g.date_vaccination.notna().mean(),1)).to_dict())
    names = set(co.case_name.dropna()); conf_names = set(co[co.case_type=="Confirmed case"].case_name.dropna()); sus_names = set(co[co.case_type=="Suspected case"].case_name.dropna()); nac_names = set(co[co.case_type=="Not a case"].case_name.dropna())
    print("'from' found in linelist names:", c["from"].isin(names).sum(), "confirmed:", c["from"].isin(conf_names).sum(), "suspected", c["from"].isin(sus_names).sum(), "notacase", c["from"].isin(nac_names).sum(), "; unique from matched:", pd.Series(c["from"].unique()).isin(names).sum(), "/", c["from"].nunique())
    print("'to' found in linelist names:", c["to"].isin(names).sum(), "confirmed:", c["to"].isin(conf_names).sum(), "; among was_case=True:", c[c.was_case==True]["to"].isin(names).sum(), "/", (c.was_case==True).sum(), "; among was_case False:", c[c.was_case==False]["to"].isin(names).sum())
    print("naming cases with contacts / confirmed cases:", c["from"].nunique(), "/", len(co[co.case_type=="Confirmed case"]))
    cz = c.groupby(["health_zone","ward"]).agg(contacts=("to","size"), naming=("from","nunique"), became_case=("was_case","sum"), lost=("status", lambda s: (s=="lost_to_followup").sum()), under=("status", lambda s: (s=="under_followup").sum()), unknown=("status", lambda s: (s=="unknown").sum())).reset_index()
    cz["confirmed"] = cz.ward.map(co[co.case_type=="Confirmed case"].groupby("ward").size()); cz["contacts_per_conf"] = (cz.contacts/cz.confirmed).round(2); cz["naming_%"] = (100*cz.naming/cz.confirmed).round(1); cz["sar_%"] = (100*cz.became_case/cz.contacts).round(1); cz["lost_%"] = (100*cz.lost/cz.contacts).round(1); print(cz.sort_values("contacts", ascending=False).to_string())
    print("overall secondary attack (was_case) %", round(100*c.was_case.mean(),1), "lost %", round(100*(c.status=="lost_to_followup").mean(),1))
    print("weekly contacts by first contact:", c.assign(w=wk(c.date_first_contact)).groupby("w").size().to_dict())
    c["days_since_last"] = (end - c.date_last_contact.fillna(c.date_first_contact)).dt.days
    print("under_followup days since last contact:", c[c.status=="under_followup"].days_since_last.describe().round(1).to_dict()); print("status by days since last contact bucket"); print(pd.crosstab(pd.cut(c.days_since_last, [-1,7,14,21,60]), c.status).to_string())
    # SAR by vaccination
    cc = c.copy(); cc["vax_before"] = cc.date_vaccination.notna() & (cc.date_vaccination <= cc.date_first_contact); print("was_case by vaccinated-before-first-contact:"); print(pd.crosstab(cc.vax_before, cc.was_case, normalize="index").round(3).to_string()); print(pd.crosstab(cc.vax_before, cc.was_case).to_string())
    print("contact age-group SAR:", cc.assign(ag=pd.cut(pd.to_numeric(cc.contact_age), [0,5,15,65,200], right=False)).groupby("ag", observed=False).was_case.agg(["mean","size"]).round(3).to_string())
    # linelist rows w/ source contact dates vs contacts was_case
    print("linelist records with source-contact dates:", (co.date_first_contact.notna()|co.date_last_contact.notna()).sum(), " contacts was_case:", c.was_case.sum())

    print("\n######## SEROSURVEY")
    s = P["serosurvey"].copy(); s["date_sampled"] = pd.to_datetime(s.date_sampled); s["age"] = pd.to_numeric(s.age)
    print("n", len(s), "unique ids", s.participant_id.nunique(), "dates", s.date_sampled.min(), s.date_sampled.max())
    print("result", s.result.value_counts().to_dict()); p = (s.result=="positive").mean(); se, sp = 0.873, 0.989; adj = (p + sp - 1)/(se + sp - 1)
    print(f"crude positivity {100*p:.1f}%  Rogan-Gladen adjusted {100*adj:.1f}%")
    m = s.merge(c, left_on=["contact_name","named_by"], right_on=["to","from"], how="left", suffixes=("","_c")); print("matched to contacts sheet:", m["to"].notna().sum(), "/", len(s))
    print("seropositive x was_case/status:"); print(pd.crosstab(m.result, m.status.fillna("unmatched"), margins=True).to_string()); print(pd.crosstab(m.result, m.was_case.fillna("unmatched"), margins=True).to_string())
    print("sample lag after last contact:", (m.date_sampled - m.date_last_contact).dt.days.describe().round(1).to_dict())
    print("in linelist by name:", s.contact_name.isin(names).sum(), "confirmed:", s.contact_name.isin(conf_names).sum())
    m["in_conf"] = m.contact_name.isin(conf_names); print("positive x in confirmed linelist"); print(pd.crosstab(m.result, m.in_conf).to_string())
    print("by zone:"); print(s.groupby("health_zone").result.agg(n="size", pos=lambda x: (x=="positive").sum()).assign(pct=lambda d: (100*d.pos/d.n).round(1)).to_string())
    print("by ward (n>=15):"); bw = s.groupby("ward").result.agg(n="size", pos=lambda x: (x=="positive").sum()).assign(pct=lambda d: (100*d.pos/d.n).round(1)); print(bw.sort_values("n", ascending=False).to_string())
    print("by age group:"); print(s.assign(ag=pd.cut(s.age, [0,5,15,65,200], right=False)).groupby("ag", observed=False).result.agg(n="size", pos=lambda x: (x=="positive").sum()).assign(pct=lambda d: (100*d.pos/d.n).round(1)).to_string())
    print("by week sampled:", s.assign(w=wk(s.date_sampled)).groupby("w").result.agg(n="size", pos=lambda x: (x=="positive").sum()).to_string())
    mm = m[m.date_vaccination.notna()]; print("vaccinated serosurvey participants:", len(mm), "positive", (mm.result=="positive").sum(), "; unvaccinated positive %", round(100*(m[m.date_vaccination.isna()].result=="positive").mean(),1), "vaccinated positive %", round(100*(mm.result=="positive").mean(),1))


def section_crosschecks(P, co):
    al = P["alerts"].copy(); al["date"] = pd.to_datetime(al.date); al["validated"] = pd.to_numeric(al.validated)
    d = al.groupby("date").validated.sum()
    ons = co.date_onset.value_counts().sort_index(); fr = co.date_onset.notna().mean()
    cmp = pd.DataFrame({"validated": d, "ll_onset": ons}).fillna(0); cmp["ll_onset_adj"] = (cmp.ll_onset/fr).round(0); cmp["gap"] = cmp.validated - cmp.ll_onset_adj
    print("share with onset:", round(fr,4)); print(cmp.to_string())
    print("sum gap to 14 Apr:", cmp.loc[:"2026-04-14","gap"].sum(), " sum gap after:", cmp.loc["2026-04-15":,"gap"].sum(), " total gap", d.sum()-len(co))
    # baseline & excess
    base = d.loc["2026-03-02":"2026-03-15"].mean(); print("baseline validated/day first 2 wks:", round(base,1))
    ex = (d - base); print("excess validated last 14 days:"); print(ex.tail(14).round(0).to_string())
    # growth: confirmed by onset, non-truncated window
    conf = co[co.case_type=="Confirmed case"]; c = conf.date_onset.value_counts().sort_index()
    for a, b in [("2026-03-16","2026-04-05"),("2026-03-23","2026-04-12"),("2026-04-06","2026-04-19"),("2026-03-16","2026-04-19")]:
        y = c.loc[a:b]; x = np.arange(len(y)); r = np.polyfit(x, np.log(y.values), 1)[0]; print(f"confirmed by onset {a}..{b}: r={r:.3f}/day doubling {np.log(2)/r:.1f} d")
    e = ex.loc["2026-04-08":"2026-04-28"]; x = np.arange(len(e)); r = np.polyfit(x, np.log(e.values), 1)[0]; print(f"excess validated alerts 8-28 Apr: r={r:.3f}/day doubling {np.log(2)/r:.1f} d")
    e = ex.loc["2026-04-19":"2026-04-28"]; x = np.arange(len(e)); r = np.polyfit(x, np.log(e.values), 1)[0]; print(f"excess validated alerts 19-28 Apr: r={r:.3f}/day doubling {np.log(2)/r:.1f} d")
    # serial interval proxy from linelist source-contact not possible; skip. Tested share per zone among validated in linelist
    print("untested share by zone:", co.groupby("health_zone").apply(lambda g: round(100*g.date_test.isna().mean(),2)).to_dict())
    # missing-ness among confirmed for key vars
    print("confirmed missing %:", (100*conf.isna().mean()).round(1).to_dict())
    # deaths by week of outcome
    dth = co[(co.outcome=="died")&(co.case_type!="Not a case")]; print("deaths by week of outcome:", dth.assign(w=dth.date_outcome.dt.to_period("W-SUN").dt.start_time).groupby("w").size().to_dict(), "no date:", dth.date_outcome.isna().sum())
    print("admissions (not ruled out) by week:", co[(co.case_type!="Not a case")].assign(w=lambda x: x.date_admission.dt.to_period("W-SUN").dt.start_time).groupby("w").size().to_dict())
    print("deaths not-a-case 46: age", pd.to_numeric(co[(co.outcome=="died")&(co.case_type=="Not a case")].age).describe().round(1).to_dict())


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    P, R = load(sys.argv[1])
    print("=" * 30, "DE-DUPLICATION", "=" * 30)
    co = dedup_linelist(P["linelist"])
    print("=" * 30, "DATA QUALITY", "=" * 30)
    section_quality(P, R, co)
    print("=" * 30, "LINE LIST / EPI SNAPSHOT", "=" * 30)
    section_linelist(P, co)
    print("=" * 30, "ALERTS, VACCINATIONS, CONTACTS, SEROSURVEY", "=" * 30)
    section_other_sheets(P, co)
    print("=" * 30, "CROSS-CHECKS", "=" * 30)
    section_crosschecks(P, co)


if __name__ == "__main__":
    main()
