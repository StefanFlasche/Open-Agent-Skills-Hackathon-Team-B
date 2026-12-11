# Real-Time Outbreak Nowcast Report (Cut-Off: {{CUTOFF_DATE}})

## 1. Executive Summary
- **Data cut-off**: `{{CUTOFF_DATE}}` (latest finalized test-reporting day: `{{FINALIZED_DATE}}`; maximum modeled delay `D_max = {{D_MAX}}` days).
- **Reporting-delay trap resolved**: Raw confirmed onset counts over the last 7 days (`{{RAW_7D}}`) severely understate true incidence due to onset-to-reporting delay (median `{{MED_DELAY}}` d, 95th percentile `{{P95_DELAY}}` d), pending lab tests, and MCAR date blanking (`f_blank = {{F_BLANK}}`).
- **Real-time 7-day nowcast**: **{{NB_GAM_7D}}** [95% PI {{NB_GAM_7D_LO}}–{{NB_GAM_7D_HI}}] via Penalized Negative Binomial GAM, cross-checked by Empirical Mack Chain-Ladder (**{{CL_7D}}**, diff `{{CROSS_DIFF}}`%) and un-truncated validated alerts (`Spearman = {{ALERTS_SPEARMAN}}`).
- **Real-time effective Rt**: **EpiNow2 GP-Renewal = {{RT_EPINOW2}}**, **Cori 7d (nowcast) = {{RT_CORI}}** — versus **Naive Cori (raw onset) = {{RT_NAIVE_RAW}}** (falsely downward-biased by reporting delay).

![Real-Time Nowcast and Effective Rt](figures/fig1_nowcast_epi_curve_and_rt.png)

## 2. Reporting Delay Distribution & Completeness
Full table: [reporting_delay_distribution.csv](outputs/reporting_delay_distribution.csv)

![Reporting Delay Distribution and Triangle](figures/fig2_reporting_delay_triangle_and_drift.png)

## 3. Zero-Leakage Retrospective Validation vs Naive Baselines
Full scorecard: [nowcast_benchmarks.csv](outputs/nowcast_benchmarks.csv)

![Retrospective Validation and Regional Trends](figures/fig3_retrospective_validation_and_zones.png)

## 4. Key Limitations & Persistent Assumptions Register
- Complete run-specific assumptions (including `Requires-Human-Review` flags for pending-test positivity and MCAR date blanking) are logged in `modeling_assumptions.md` and `outputs/modeling_assumptions.csv`.
