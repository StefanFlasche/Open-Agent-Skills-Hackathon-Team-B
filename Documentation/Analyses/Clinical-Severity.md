# Clinical Severity Estimates

> [!NOTE]
> **Status:** Completed · **Data cut-off:** 2026-04-28 · **Published to wiki:** 2026-12-10 · **Originating skill:** `outbreak-severity` · **Parent hub:** [Analyses](../Analyses.md)

[[_TOC_]]

- **Data cut-off**: End of **28 April 2026** (extract taken morning of 29 April 2026; source `data-scenario-B/processed/outbreak_data_processed_2026-04-29.xlsx`)
- **Base dataset**: Deduplicated line list (**51,672** records after merging 1,285 partial duplicates via the staged 7-key rule: **8,640 confirmed**, **1,928 suspected**, **41,104 ruled out**, and **120 deaths** among non-ruled-out alerts [116 confirmed, 4 suspected] plus 46 deaths among ruled-out records).
- **Data governance**: Aggregates only; no personal identifiers (names or record IDs) appear in any output.

---

## 1. Executive Summary — The Full Severity Pyramid

Because the outbreak is growing rapidly and 44% of confirmed cases have pending outcomes (with death lagging symptom onset by a right-truncation-adjusted mean of **13.1 days**, versus **9.8 days** for recovery) alongside **5.96% random blanking** of the `outcome` column, naive fatality ratios severely understate true clinical severity (**1.34%** of all confirmed; **2.38%** of resolved). Accounting for both right-truncation and random blanking yields consistent severity estimates across three independent statistical frameworks:

| Severity Metric | Primary Estimate [95% CI / CrI] | Method & Denominator | Cross-Validation / Context |
|---|---:|---|---|
| **Infection Fatality Ratio (IFR)** | **1.25%** [0.78–1.89%] | SEIRV ascertainment ρ = 40.1% [28.7–57.6%] × delay+blank-adj CFR | Range **0.64%–1.58%** across ρ ∈ [20%, 49.6%]; **1.37%** if adjusting for 93.4% alert investigation |
| **Infection Hospitalization Ratio (IHR)** | **6.14%** [4.11–8.49%] | SEIRV ascertainment ρ = 40.1% × delay-adj CHR | Range **3.10%–7.68%** across ρ ∈ [20%, 49.6%] |
| **Case Hospitalization Ratio (CHR)** | **15.48%** [14.69–16.24%] | Delay-adjusted (Gamma Onset→Adm, mean 2.20 d; 1,239 / 8,003 eff. confirmed) | Uses `hospital` column (0% random blanking), not `date_admission` |
| **Case Fatality Ratio (CFR)** | **3.19%** [2.44–4.15%] | Delay+blank-adj Gamma Onset→Death (mean 13.08 d; 1,000-draw joint bootstrap) | Weibull **3.09%**, Lognormal **3.58%**, IPW Aalen-Johansen **2.94%** [2.34–3.68%], Cohort ≤12 Apr **2.92%** *(Naive biased: 1.34% all / 2.38% resolved)* |
| **Hospital Fatality Ratio (HFR)** | **16.84%** [13.73–19.95%] | Delay+blank-adj Gamma Onset→Death among admitted (88 / 556 eff. admitted) | Adm→Death Weibull **17.19%**; IPW Aalen-Johansen **15.96%** (~1 in 6 admitted cases dies) |
| **Non-Hospitalized CFR** | **0.73%** [0.43–1.02%] | Delay+blank-adj among non-admitted confirmed (21 / 3,080 eff.) | **19.8%** of all confirmed deaths (23/116) occurred without recorded admission |

Full table: [severity_pyramid_summary.csv](../.attachments/clinical-severity/severity_pyramid_summary.csv)

![CFR Estimator Comparison and Competing-Risks Curves](../.attachments/clinical-severity/fig1_severity_methods_and_pyramid.png)

---

## 2. Age-Specific U-Shaped Severity Profile

Severity follows a pronounced **U-shaped curve** across age, with the highest clinical risks at both extremes of life (**ages 1–2** and **75+**):

### Standard Census Age Groups (with Unknown Shown Explicitly)
Source: [severity_by_age.csv](../.attachments/clinical-severity/severity_by_age.csv)

| Age Group | Confirmed (with onset) | Admitted | Obs. Deaths | Delay-Adj. CHR [95% CI] | Delay+Blank-Adj. CFR [95% CI] | HFR [95% CI] | Implied IHR [95% CrI] | Implied IFR [95% CrI] |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **0–4** | 1,440 | 356 | 35 | **25.22%** [22.95–27.48%] | **5.67%** [3.90–7.44%] | 19.81% [13.75–25.86%] | 10.00% [6.61–13.94%] | 2.20% [1.30–3.48%] |
| **5–14** | 2,835 | 300 | 32 | **10.83%** [9.67–11.98%] | **2.72%** [1.82–3.62%] | 19.87% [13.11–26.63%] | 4.28% [2.84–6.01%] | 1.06% [0.62–1.69%] |
| **15–64** | 3,114 | 403 | 25 | **13.20%** [12.00–14.40%] | **1.94%** [1.21–2.67%] | 11.74% [6.93–16.54%] | 5.23% [3.47–7.35%] | 0.76% [0.42–1.22%] |
| **65+** | 358 | 113 | 8 | **32.39%** [27.48–37.30%] | **5.22%** [1.81–8.64%] | 16.56% [6.39–26.72%] | 12.86% [8.36–18.29%] | 2.03% [0.65–3.80%] |
| **Unknown** | 429 | 67 | 9 | 16.01% [12.49–19.52%] | 4.90% [1.87–7.93%] | 16.63% [3.72–29.54%] | 6.32% [3.98–9.31%] | 1.90% [0.73–3.48%] |

- **Fine age resolution (`severity_by_age.csv`)**: Splitting `0–4` and `65+` reveals that **toddlers aged 1–2** face **29.97% CHR** and **7.14% CFR** [4.35–9.93%] (1.5×–1.7× higher than ages 3–4 at 20.26% CHR / 4.20% CFR), while **adults aged 75+** face **33.27% CHR** and **7.62% CFR** [1.94–13.30%]. Working-age adults **30–49** have the lowest CFR (**0.93%** [0.05–1.80%]).
- **Conditional HFR pattern**: Although children `5–14` have the lowest admission rate (10.8%), those who *are* admitted have a high HFR (**19.87%**), indicating strong clinical severity selection at admission.

![U-Shaped Continuous Age Severity Curves](../.attachments/clinical-severity/fig2_age_severity_curves.png)

---

## 3. Clinical Progression Timelines & Hospital Mortality

Source: [clinical_progression_delays.csv](../.attachments/clinical-severity/clinical_progression_delays.csv)

| Clinical Interval (Confirmed Cases) | Best-AIC Family | n | RT-Adjusted Mean [95% CI] | SD | Median | 95th Pct |
|---|---|---:|---:|---:|---:|---:|
| **Onset → Admission** | Weibull *(Gamma tie)* | 1,172 | **2.19 d** [2.13–2.26] | 1.10 d | 2.08 d | 4.18 d |
| **Onset → Recovery** | Gamma | 4,235 | **9.83 d** [9.55–10.13] | 5.76 d | 8.73 d | 20.81 d |
| **Onset → Death** | Gamma | 101 | **13.08 d** [10.97–15.71] | 5.83 d | 12.22 d | 23.91 d |
| **Admission → Recovery (LOS)** | Weibull | 551 | **7.59 d** [6.82–8.40] | 5.01 d | 6.66 d | 17.15 d |
| **Admission → Death (LOS)** | Weibull | 83 | **10.83 d** [8.68–13.43] | 5.50 d | 10.24 d | 20.79 d |

- **Ilvelko Referral Hospital vs local hospitals**: Unadjusted HFR is **23.45%** among patients referred from other wards to Ilvelko Hospital (*n* = 199), **16.75%** in other local ward hospitals (*n* = 836), and **10.33%** among Ilvelko local residents (*n* = 204). Adjusted for age and sex, the point estimate for referred patients remains elevated (**RR = 1.32** [0.76–2.28], *p* = 0.33 vs other local; **RR = 0.61** [0.28–1.35] for Ilvelko local), consistent with severity-based referral triage rather than a statistically proven facility effect.
- **Non-hospitalized deaths (23 of 116 confirmed deaths = 19.8%)**: Half (**12/23**) occurred in **Lifelo** (26% of Lifelo's confirmed deaths were un-admitted), and their median onset-to-reporting delay was **6 days** vs **4 days** for hospitalized deaths—pointing to delayed care-seeking or access barriers in the earliest-hit zone. None of the 23 non-hospitalized deaths were aged `65+` (all 9 confirmed `65+` deaths were hospitalized).

---

## 4. Risk Factors, Vaccine Protection & Death Reconciliation

Sources: [severity_stratified_risk_factors.csv](../.attachments/clinical-severity/severity_stratified_risk_factors.csv) | [non_case_and_suspected_deaths_reconciliation.csv](../.attachments/clinical-severity/non_case_and_suspected_deaths_reconciliation.csv) | [ifr_ihr_sensitivity.csv](../.attachments/clinical-severity/ifr_ihr_sensitivity.csv)

- **Sex, geography & temporal stability**: Multivariable regression shows **no statistically significant difference** in hospitalization or fatality by sex (`Male vs Female` CHR OR = 1.03 [0.91–1.18], *p* = 0.61; CFR RR = 0.84 [0.56–1.27], *p* = 0.42), health zone (all *p* > 0.15), or calendar week through 28 April (CHR OR/week = 0.98, *p* = 0.45; CFR RR/week = 1.05 [0.86–1.29], *p* = 0.60).
- **Causal Vaccine Effectiveness against Severe Disease**: In a causal test-negative design comparing hospitalized confirmed cases vs test-negative controls (classifying post-onset vaccinations as unvaccinated at onset, adjusted for calendar day, ward, and age), vaccination ≥ 18 days before onset (≥ 14–15 days before infection) provides **54.6% VE against hospitalized H5N12** (95% CI: **30.0%–70.5%**, *p* = 0.00034). Conditional on already being a confirmed case, hospitalization OR is **0.88** [0.57–1.35] (*p* = 0.55) and death RR is **0.94** [0.13–6.78] (only 1 death among 189 confirmed cases vaccinated ≥ 18d prior), indicating severe-disease protection is driven primarily by preventing infection/clinical disease.
- **Death count reconciliation (all 166 deduplicated deaths)**:
  - **116 confirmed** + **4 suspected** (reported 27–28 April, awaiting test) = **120 deaths** among non-ruled-out alerts, 2 fewer than the brief's 122 (explained by ~5.96% random blanking of `outcome` in the line list).
  - **46 deaths among "Not a case"** (median age 31.5 vs 10.0 for confirmed; onsets spanning 3 March–20 April) represent fatal background non-H5N12 illnesses (or potential false-negative tests; flagged in Open Question Q4) and are excluded from H5N12 severity denominators.

![Clinical Progression Delays, Multivariable Risk Factors, and IFR/IHR Sensitivity](../.attachments/clinical-severity/fig3_clinical_delays_and_risk_factors.png)

---

## 5. Key Limitations & Caveats

1. **Ascertainment uncertainty drives IFR/IHR bounds**: While CFR (**3.19%**) and CHR (**15.48%**) are tightly pinned by line-list data, IFR (**1.25%**) and IHR (**6.14%**) scale directly with city-wide infection ascertainment ρ (SEIRV posterior 40.1% [28.7–57.6%]; watched-contact serosurvey ceiling 49.6%). Across ρ ∈ [20%, 49.6%], IFR spans **0.64%–1.58%** (or **0.68%–1.69%** if 6.6% of fatal alerts go uninvestigated).
2. **Future hospital saturation risk**: Although CFR was stable through 28 April, outbreak bed occupancy is already near/above designated capacity (840 beds) and projected to surge sharply in May; overwhelmed clinical care could raise HFR and community mortality above late-April estimates.
3. **Random blanking & unrecorded outcomes**: Adjusting for 5.96% random blanking of `outcome` assumes missingness is completely at random (supported by similar blanking across admitted [4.4%] vs non-admitted [5.8%] and age groups).
4. **No comorbidity or clinical discharge dates**: `date_outcome` records clinical recovery or death rather than guaranteed physical hospital discharge, and comorbidities are not recorded in the line list.
5. **Persistent Modeling Assumptions Register**: All 12 run-specific assumptions (including `Requires-Human-Review` items for MCAR outcome blanking, physical hospital LOS, and community fatal capture) are logged in `modeling_assumptions.md` and [modeling_assumptions.csv](../.attachments/clinical-severity/modeling_assumptions.csv).

---

## Probabilistic & Naive Baseline Benchmarks

Source: [severity_benchmarks.csv](../.attachments/clinical-severity/severity_benchmarks.csv)

| benchmark | unit | calibrated_est | naive_baseline | diff_cal_minus_naive | naive_rel_bias_pct |
|---|---|---|---|---|---|
| CFR vs Naive All-Confirmed | % | 3.19 | 1.34 | 1.85 | -57.9 |
| CFR vs Naive Resolved-Only | % | 3.19 | 2.38 | 0.81 | -25.3 |
| Onset->Death Delay vs Naive Sample Mean | days | 13.08 | 9.72 | 3.36 | -25.7 |
| Staged 7-Key Dedup vs Naive Exact Dedup | rows | 51672 | 52475 | -803 | 1.55 |
| CHR vs Naive date_admission CHR | % | 15.48 | 14.37 | 1.11 | -7.1 |
| HFR vs Naive All-Admitted HFR | % | 16.84 | 7.08 | 9.76 | -58 |
| Causal Hosp TND VE (>=18d) vs Naive Crude VE | % | 54.6 | 25.8 | 28.8 |  |
| U-Shaped Age GAM vs Linear-Age GLM (CHR AIC) | AIC | 6025.8 | 6199.9 | -174 |  |
| U-Shaped Age GAM vs Linear-Age GLM (CFR AIC) | AIC | 1019.8 | 1030.4 | -10.6 |  |

---

## Data Capabilities & Modeling Choices

> [!TIP]
> **Selected Model Tier:** Full Clinical Severity Suite · **Regions:** 30 · **Age data:** TRUE · **Source:** [data_capabilities.csv](../.attachments/clinical-severity/data_capabilities.csv)

Source: [modeling_choices.csv](../.attachments/clinical-severity/modeling_choices.csv)

| choice_id | category | decision | evidence_type | sensitivity_tested |
|---|---|---|---|---|
| MC01 | Parsimony / Model tier | Selected Full Clinical Severity Suite matching available columns (age=TRUE, hosp=TRUE, vacc=TRUE) | Parsimony | TRUE |
| MC02 | Deduplication | Staged 7-key union-find deduplication before any counts | Empirical | TRUE |
| MC03 | Primary CFR estimator | Right-truncated Gamma Onset->Death + blanking adjustment + 1,000-draw joint bootstrap | Empirical | TRUE |
| MC04 | Competing risks cross-check | IPW Aalen-Johansen excluding blank-outcome resolved cases | Empirical | TRUE |
| MC05 | Hospitalization definition | Define hospitalization via !is.na(hospital) rather than date_admission | Empirical | TRUE |
| MC06 | IFR ascertainment propagation | 2,000-draw MC propagation using Serosurvey-anchored prior rho + 2D sensitivity grid | Prior | TRUE |
| MC07 | Age & causal VE modeling | U-shaped thin-plate spline GAM benchmarked against linear-age GLM + causal Hosp TND VE | Empirical | TRUE |

---

## Modeling Integrity Audit (12 Gates)

Source: [modeling_audit_summary.csv](../.attachments/clinical-severity/modeling_audit_summary.csv)

| gate | dimension | status | detail |
|---|---|---|---|
| M1 | Data capability & scope honesty | PASS | scope=auto, n_regions=30, has_age=true, tier="Full Clinical Severity Suite" |
| M2 | Choices & assumptions register | PASS | choices=7 (ok=true); assumptions=12 (csv_ok=true, md_ok=true, human_review=3) |
| M3 | Anti-data-leakage (code audit) | SKIP | N/A — no hindcast/backtest block in supplied script(s) |
| M4 | Anti-cheating (no hardcoded answers) | PASS | 0 hardcoded scenario names/dates/paths across 1 script(s) |
| M5 | Optimization & estimation integrity | PASS | CFR_finite=true; age_GAMs_ok=true (has_age=true) |
| M6 | Multi-framework cross-validation | PASS | /Gamma CFR - IPW Aalen-Johansen/ = 0.25 pp (<=1.0 pp) |
| M7 | Calibration honesty (anti-gaming) | PASS | Primary CFR 95% CI width = 1.71 pp (bounded 0.05..15.0 pp) |
| M8 | Genuine skill over naive baselines | PASS | Calibrated CFR (3.19%) > naive (1.34%/2.38%); Delay (13.08d) > naive (9.72d) |
| M9 | Parsimony & complexity honesty | PASS | parsimony_logged=true; linear_age_baseline=true (has_age=true) |
| M10 | Sensitivity & uncertainty transparency | PASS | 10 sensitivity/scenario rows documented |
| M11 | Prose-to-artifact traceability | PASS | no_placeholders=true; limitations_section=true; csv_numbers_traced=3 |
| M12 | Reproducibility & zero PII leakage | PASS | seed_present=true; scanned 11 CSVs -> 0 PII hits |

---

## Attached Data & Figures

### Aggregate CSV Outputs

- [clinical_progression_delays.csv](../.attachments/clinical-severity/clinical_progression_delays.csv)
- [data_capabilities.csv](../.attachments/clinical-severity/data_capabilities.csv)
- [ifr_ihr_sensitivity.csv](../.attachments/clinical-severity/ifr_ihr_sensitivity.csv)
- [modeling_assumptions.csv](../.attachments/clinical-severity/modeling_assumptions.csv)
- [modeling_choices.csv](../.attachments/clinical-severity/modeling_choices.csv)
- [non_case_and_suspected_deaths_reconciliation.csv](../.attachments/clinical-severity/non_case_and_suspected_deaths_reconciliation.csv)
- [run_metadata.csv](../.attachments/clinical-severity/run_metadata.csv)
- [severity_benchmarks.csv](../.attachments/clinical-severity/severity_benchmarks.csv)
- [severity_by_age.csv](../.attachments/clinical-severity/severity_by_age.csv)
- [severity_pyramid_summary.csv](../.attachments/clinical-severity/severity_pyramid_summary.csv)
- [severity_stratified_risk_factors.csv](../.attachments/clinical-severity/severity_stratified_risk_factors.csv)
- [modeling_audit_summary.csv](../.attachments/clinical-severity/modeling_audit_summary.csv)

### Figures

- [fig1_severity_methods_and_pyramid.png](../.attachments/clinical-severity/fig1_severity_methods_and_pyramid.png)
- [fig2_age_severity_curves.png](../.attachments/clinical-severity/fig2_age_severity_curves.png)
- [fig3_clinical_delays_and_risk_factors.png](../.attachments/clinical-severity/fig3_clinical_delays_and_risk_factors.png)
