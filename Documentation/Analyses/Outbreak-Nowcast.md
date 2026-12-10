# Real-Time Outbreak Nowcast

> [!NOTE]
> **Status:** Completed · **Data cut-off:** 2026-04-28 · **Published to wiki:** 2026-12-10 · **Originating skill:** `outbreak-nowcast` · **Parent hub:** [Analyses](../Analyses.md)

[[_TOC_]]

## 1. Executive Summary
- **Data cut-off**: `2026-04-28` (latest finalized laboratory reporting day: `2026-04-26`; maximum modeled reporting delay `D_max = 13` days).
- **Reporting-delay decline fallacy resolved**: Raw confirmed cases by `date_onset` plummet over the final 7 days (`2026-04-22` to `2026-04-28`) to **1,908** cases purely because of onset-to-reporting delay (median **4.0 days**, 95th percentile **10.0 days**), pending laboratory tests on `2026-04-27`–`2026-04-28` (1,928 suspected cases; recent finalized test positivity **46.4%**), and MCAR date blanking (`5.38%` onset, `5.72%` reporting; inflation factor `1.057`).
- **Real-time 7-day nowcast**: **8,969** confirmed cases via Penalized Negative Binomial GAM (`mgcv::gam` REML, `theta = 106.56`), cross-checked against Empirical Mack Chain-Ladder (**6,869**, relative difference **23.4%**) and independent un-truncated excess validated alerts (**Spearman ρ = 0.981**).
- **Real-time effective Rt cross-check**:
  - **EpiNow2 GP-Renewal (nowcasted curve)**: **1.39** (`EpiNow2-style GP-Renewal, R Matern-3/2 Laplace fallback; EpiNow2 pkg not installed`)
  - **Cori (2013) 7-day sliding-window (nowcasted curve)**: **1.38** (`Cori (2013) exact conjugate Gamma-Poisson, tau=7d; mathematically identical to EpiEstim`)
  - **Naive Cori 7-day (raw unadjusted onset — BIASED)**: **0.63** — demonstrating the dangerous false "outbreak is over (`Rt < 1.0`)" signal caused by right-truncation.

![Real-Time Nowcast and Effective Rt](../.attachments/outbreak-nowcast/fig1_nowcast_epi_curve_and_rt.png)

## 2. Reporting Delay Distribution & Completeness
Full delay table: [reporting_delay_distribution.csv](../.attachments/outbreak-nowcast/reporting_delay_distribution.csv)

- Onset-to-reporting delay has median **4.0 days** and 95th percentile **10.0 days** (`D_max = 13` days covers ~99% of reports).
- Comparing the recent 21-day reporting window against full-history empirical Chain-Ladder probabilities confirms near-stationary reporting delays, while the reporting-triangle heatmap isolates the unobserved lower-right cells (`t + d > 2026-04-26`) predicted by NB-GAM and Chain-Ladder.

![Reporting Delay Distribution and Triangle](../.attachments/outbreak-nowcast/fig2_reporting_delay_triangle_and_drift.png)

## 3. Zero-Leakage Retrospective Validation vs Naive Baselines
Full benchmark scorecard: [nowcast_benchmarks.csv](../.attachments/outbreak-nowcast/nowcast_benchmarks.csv)

Strictly censoring the linelist to `date_reporting <= T_eval` at two historical evaluation cut-offs (`2026-04-14` and `2026-04-18`) and scoring 10-day incomplete windows against eventual ground-truth onset totals:
- **As-of `2026-04-14`**: NB-GAM Primary achieved **WIS = 13.26** (`relWIS = 0.113`, an **88.7% WIS reduction** vs Naive Raw Onset **117.11**), **CRPS = 17.26**, **MAE = 23.35**, **Bias = +11.5%** (vs **−61.6%** for Raw Onset), and **95% PI coverage = 80%** (`rel95 sharpness = 0.245`). It also outperformed Mack Chain-Ladder (**WIS = 35.78**), Naive Shifted Reporting Date (**WIS = 52.03**), and Naive Flat Persistence (**WIS = 146.88**).
- **As-of `2026-04-18`**: NB-GAM Primary achieved **WIS = 11.55** (`relWIS = 0.068` vs Raw Onset **168.93**), **CRPS = 16.36**, **MAE = 23.95**, **Bias = +7.6%**, and **95% PI coverage = 100%**.

![Retrospective Validation and Regional Trends](../.attachments/outbreak-nowcast/fig3_retrospective_validation_and_zones.png)

## 4. Key Limitations, Caveats & Persistent Assumptions Register
1. **Pending laboratory tests on the final 2 reporting days (`2026-04-27`–`2026-04-28`)**: Excluding unfinalized reporting days prevents lab backlog from distorting the delay curve, but the final 2 onset days rely on smooth NB-GAM log-linear continuation and recent finalized test positivity (**46.4%**).
2. **MCAR date blanking**: Adjusting for missing `date_onset` (`5.38%`) and `date_reporting` (`5.72%`) assumes missingness is random across onset dates.
3. **Full Assumptions Register**: All 10 run-specific assumptions (including `Requires-Human-Review` flags and sensitivity checks across `D_max` and pending-test positivity) are logged in `modeling_assumptions.md` and [modeling_assumptions.csv](../.attachments/outbreak-nowcast/modeling_assumptions.csv).

---

## Data Capabilities & Modeling Choices

> [!TIP]
> **Selected Model Tier:** Tier 2: Multi-Method Reporting-Triangle Nowcast (NB-GAM + Chain-Ladder + Dual Rt + 5 regions) · **Regions:** 5 · **Age data:** TRUE · **Source:** [data_capabilities.csv](../.attachments/outbreak-nowcast/data_capabilities.csv)

Source: [modeling_choices.csv](../.attachments/outbreak-nowcast/modeling_choices.csv)

| choice_id | category | decision | evidence_type | sensitivity_tested |
|---|---|---|---|---|
| MC01 | Parsimony / Model tier | Selected Tier 2: Multi-Method Reporting-Triangle Nowcast (NB-GAM + Chain-Ladder + Dual Rt + 5 regions) | Parsimony | TRUE |
| MC02 | Primary nowcast model | Penalized Negative Binomial GAM (mgcv::gam REML) on strictly finalized triangle cells | Empirical | TRUE |
| MC03 | Independent cross-check | Empirical Mack Chain-Ladder (baselinenowcast-style) + un-truncated alerts check | Cross-Check | TRUE |
| MC04 | Pending-test & blanking handling | Exclude unfinalized test-pending reporting days (>2026-04-26) from delay fit; apply MCAR date-blanking factor 1.057 | Empirical | TRUE |
| MC05 | Validation hygiene | Zero-leakage retrospective validation at T_cutoff-14d & T_cutoff-10d vs 3 naive baselines | Structural | TRUE |
| MC06 | Real-time Rt cross-check | Run BOTH EpiNow2 (EpiNow2-style GP-Renewal (R Matern-3/2 Laplace fallback; EpiNow2 pkg not installed)) and Cori 7d (Cori (2013) exact conjugate Gamma-Poisson (tau=7d; mathematically identical to EpiEstim)) on nowcasted onset vs naive raw-onset Cori | Cross-Check | TRUE |

---

## Rt Method Cross-Check (Primary vs EpiNow2 vs Cori)

Source: [rt_comparison.csv](../.attachments/outbreak-nowcast/rt_comparison.csv)

| Rt Method | Backend / Implementation | Cut-Off Rt [95% CrI] | Peak Observed Rt | Mean Observed Rt | Observed Days |
|---|---|---|---:|---:|---:|
| Primary Model Rt | Mechanistic NGM / Renewal | 1.39 [1.18-1.62] | 1.53 | 1.42 | 35 |
| EpiNow2 GP-Renewal | EpiNow2-style GP-Renewal (R Matern-3/2 Laplace fallback; EpiNow2 pkg not installed) | 1.39 [1.18-1.62] | 1.53 | 1.42 | 35 |
| Cori (2013) 7d Sliding-Window | Cori (2013) exact conjugate Gamma-Poisson (tau=7d; mathematically identical to EpiEstim) | 1.38 [1.35-1.41] | 1.92 | 1.50 | 39 |

---

## Modeling Integrity Audit (12 Gates)

Source: [modeling_audit_summary.csv](../.attachments/outbreak-nowcast/modeling_audit_summary.csv)

| gate | dimension | status | detail |
|---|---|---|---|
| M1 | Data capability & scope honesty | PASS | scope=nowcast, n_regions=5, has_age=true, tier="Tier 2: Multi-Method Reporting-Triangle Nowcast (NB-GAM + Chain-Ladder + Dual Rt + 5 regions)" |
| M2 | Choices & assumptions register | PASS | choices=6 (ok=true); assumptions=10 (csv_ok=true, md_ok=true, human_review=2) |
| M3 | Anti-data-leakage (code audit) | PASS | 0 temporal leakage patterns (neutral init, cutoff-sliced covariates & priors) |
| M4 | Anti-cheating (no hardcoded answers) | PASS | 0 hardcoded scenario names/dates/paths across 2 script(s) |
| M5 | Optimization & estimation integrity | PASS | NB-GAM converged=true, theta=106.56 |
| M6 | Retrospective & dual-Rt validation | PASS | as-of 2026-04-14 WIS=13.26, CRPS=17.26, 95%PI=80%; Rt: EpiNow2=35d, Cori=39d |
| M7 | Calibration honesty (anti-gaming) | PASS | cov95=80% (>=70%), cov50=40%, rel95_width=0.245 (0.05..2.5) |
| M8 | Genuine skill over naive baselines | PASS | Primary WIS=13.26 vs RawOnset=117.11 (relWIS=0.113) & Persist=146.88 |
| M9 | Parsimony & complexity honesty | PASS | parsimony_logged=true; chain_ladder_benchmark=true |
| M10 | Sensitivity & uncertainty transparency | PASS | 6 sensitivity/scenario rows documented |
| M11 | Prose-to-artifact traceability | PASS | no_placeholders=true; limitations_section=true; csv_numbers_traced=3 |
| M12 | Reproducibility & zero PII leakage | PASS | seed_present=true; scanned 10 CSVs -> 0 PII hits |

---

## Attached Data & Figures

### Aggregate CSV Outputs

- [daily_nowcast.csv](../.attachments/outbreak-nowcast/daily_nowcast.csv)
- [data_capabilities.csv](../.attachments/outbreak-nowcast/data_capabilities.csv)
- [modeling_assumptions.csv](../.attachments/outbreak-nowcast/modeling_assumptions.csv)
- [modeling_choices.csv](../.attachments/outbreak-nowcast/modeling_choices.csv)
- [nowcast_benchmarks.csv](../.attachments/outbreak-nowcast/nowcast_benchmarks.csv)
- [regional_nowcast.csv](../.attachments/outbreak-nowcast/regional_nowcast.csv)
- [reporting_delay_distribution.csv](../.attachments/outbreak-nowcast/reporting_delay_distribution.csv)
- [rt_comparison.csv](../.attachments/outbreak-nowcast/rt_comparison.csv)
- [run_metadata.csv](../.attachments/outbreak-nowcast/run_metadata.csv)
- [sensitivity_and_scenarios.csv](../.attachments/outbreak-nowcast/sensitivity_and_scenarios.csv)
- [modeling_audit_summary.csv](../.attachments/outbreak-nowcast/modeling_audit_summary.csv)

### Figures

- [fig1_nowcast_epi_curve_and_rt.png](../.attachments/outbreak-nowcast/fig1_nowcast_epi_curve_and_rt.png)
- [fig2_reporting_delay_triangle_and_drift.png](../.attachments/outbreak-nowcast/fig2_reporting_delay_triangle_and_drift.png)
- [fig3_retrospective_validation_and_zones.png](../.attachments/outbreak-nowcast/fig3_retrospective_validation_and_zones.png)
