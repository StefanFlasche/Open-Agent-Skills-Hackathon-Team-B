# {{horizon_weeks}}-Week Outbreak Forecast: {{outbreak_title}}

- **Data cut-off**: End of **{{cutoff_date}}** (source: `{{input_path}}`)
- **Forecast horizon**: **{{forecast_start}} – {{forecast_end}}** ({{horizon_days}} days)
- **Primary model**: Spatial-age metapopulation SEIRV model ({{n_wards}} wards × 4 age groups) with Bayesian posterior uncertainty, calibrated to un-truncated daily validated alerts, age-stratified confirmed cases, mobility matrix, daily ward vaccinations, and empirical causal VE & serosurvey priors
- **Data governance**: Aggregates only; no personal identifiers (names or record IDs) appear in any output.

---

## 1. Executive Summary

- **Current trajectory ({{cutoff_date}})**: State $R_t$ [95% CrI] and un-truncated excess validated alerts/day. Explicitly note that any recent decline in raw onset counts is caused by reporting/testing delays, **not** a real decline.
- **Expected epidemic peak**: **{{peak_date_med}}** [95% PI: {{peak_date_lo95}} – {{peak_date_hi95}}] at **{{peak_daily_cases_med}} confirmed cases/day by onset** [95% PI: {{peak_daily_cases_lo95}} – {{peak_daily_cases_hi95}}].
- **Projected {{horizon_weeks}}-week totals ({{forecast_start}} – {{forecast_end}})**:
  - **Confirmed cases (by onset date)**: **{{cases_onset_total}}** [95% PI: {{cases_onset_lo95}} – {{cases_onset_hi95}}]
  - **Confirmed cases (by reporting date)**: **{{cases_rep_total}}** [95% PI: {{cases_rep_lo95}} – {{cases_rep_hi95}}]
  - **True latent infections**: **{{infections_total}}** [95% PI: {{infections_lo95}} – {{infections_hi95}}]
  - **Hospital admissions**: **{{admissions_total}}** [95% PI: {{admissions_lo95}} – {{admissions_hi95}}]
  - **Deaths (delay- & blanking-adjusted)**: **{{deaths_total}}** [95% PI: {{deaths_lo95}} – {{deaths_hi95}}]
- **Hospital surge warning**: Peak outbreak bed demand **{{peak_beds_city}}** [95% PI: {{peak_beds_lo95}} – {{peak_beds_hi95}}] vs **{{designated_beds_total}}** designated outbreak beds (and referral hospital peak vs designated beds). Note reporting-lag gap and recommend verification against live hospital bed returns.
- **Vaccination impact**: Summarize causal VE, doses to date, and cases/admissions/deaths averted vs the no-vaccination counterfactual (and note the 14-day immunity lag for future supply surges).

---

## 2. Weekly & Cumulative City-Wide Forecast

Source: [weekly_city_forecast.csv](outputs/weekly_city_forecast.csv) | Daily series: [daily_city_forecast.csv](outputs/daily_city_forecast.csv)

| Forecast Period | Confirmed Cases (Onset) [95% PI] | Confirmed Cases (Reporting) [95% PI] | True Infections [95% PI] | Hospital Admissions [95% PI] | Peak Outbreak Beds (Referral) | Deaths [95% PI] | End-of-Period $R_t$ [95% CrI] |
|---|---:|---:|---:|---:|---:|---:|---:|
| {{populate_rows_from_weekly_city_forecast_csv}} | | | | | | | |

![City Confirmed Cases and Rt Forecast](figures/fig1_city_forecast_cases_rt.png)

![Clinical Burden: Admissions, Outbreak Beds, and Deaths](figures/fig2_clinical_burden_beds_deaths.png)

---

## 3. Geographic & Age-Group Outlook

- **By Health Zone** ([health_zone_forecast.csv](outputs/health_zone_forecast.csv)): Table of all health zones with population, alert investigation rate, cumulative observed confirmed cases, projected peak date, 4-week confirmed cases [95% PI], rate per 100k, admissions, and deaths.
- **By Ward** ([ward_forecast.csv](outputs/ward_forecast.csv)): Highlight highest-volume wards, explicitly noting alert investigation rates and flagging small-population wards (`< 10,000` residents).
- **By Age Group** ([age_group_forecast.csv](outputs/age_group_forecast.csv)): Table of `0-4`, `5-14`, `15-64`, `65+` with delay-adjusted CHR/CFR and projected 4-week cases, admissions, and deaths.

![Health Zones and Top Wards Forecast](figures/fig3_health_zones_and_wards.png)

---

## 4. Data-Derived Parameters & Data Quality

Source: [parameter_estimates.csv](outputs/parameter_estimates.csv)

- **Deduplication**: Raw rows (`{{raw_rows}}`) → merged (`{{merged_rows}}`) → deduplicated (`{{dedup_rows}}`: confirmed, suspected awaiting test, ruled out, deaths).
- **Natural history & delays**: Serial interval, incubation period, onset-to-reporting, onset-to-admission, onset-to-death, hospital LOS.
- **Severity & causal VE**: Delay-+blanking-adjusted CFR (contrasted with biased naive ratios), delay-adjusted CHR, causal TND VE ($\ge 18$d before onset) & contacts cohort VE, serosurvey Rogan-Gladen prevalence & ascertainment context, SEIRV posterior $R_0$, $\alpha_{\text{mob}}$, $\rho$, and $\text{VE}$.

---

## 5. Validation, Secondary Benchmark & Policy Scenarios

Source: [sensitivity_and_scenarios.csv](outputs/sensitivity_and_scenarios.csv)

- **Retrospective hindcasts**: Report 14-day and 7-day holdout MAE, MAPE, bias, and 50%/95% PI coverage.
- **Secondary Renewal Benchmark**: Compare peak date, peak daily cases, and 4-week total against the primary SEIRV 95% PI.
- **Sensitivity & vaccination scenarios table**: Populate directly from `sensitivity_and_scenarios.csv` (ascertainment $\rho$, generation time $T_g$, baseline vs 2× supply vs halt vs counterfactual no-vaccination).

![Diagnostics: Hindcast, Causal VE Profile, and Scenarios](figures/fig4_diagnostics_backtest_sensitivity.png)

---

## 6. Limitations, Caveats & Human Review Checklist

1. **Ascertainment ($\rho$) uncertainty**: Largest driver of peak height and total cases; recommend random population serosurvey.
2. **Behavioral/NPI stability**: Assumes no new NPIs or abrupt contact-rate reductions.
3. **Hospital bed occupancy**: Derived from clinical `date_outcome` (not physical discharge), includes steady-state non-case outbreak-ward beds, and compares against designated outbreak beds only; verify daily against live hospital bed returns.
4. **Vaccination supply & schedule**: Assumes continuation of recent daily dose supply allocated proportionally to ward population under a single-dose schedule.
5. **Surveillance & lab saturation**: Assumes alert investigation rates and lab throughput do not degrade during peak demand.
