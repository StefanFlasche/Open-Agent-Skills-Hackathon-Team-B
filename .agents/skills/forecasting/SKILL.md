---
name: forecasting
description: Generate methodologically rigorous, policy-ready outbreak forecasts and
  short-to-medium-term scenario projections from processed surveillance data. Use when
  asked to forecast an outbreak, project future cases, hospitalisations, bed demand or
  deaths, estimate epidemic trajectory or Rt for upcoming weeks, evaluate surge capacity,
  or produce forecasting estimates from processed outbreak datasets.
---

# Outbreak Forecasting & Scenario Projection

Produce transparent, uncertainty-quantified, decision-ready outbreak forecasts that balance **epidemiological rigour**, **parsimonious model complexity**, and **direct policy utility**.

## Inputs

- **Required:**
  - Processed surveillance line list (CSV, Parquet, or Excel workbook) with case classification (`confirmed`, `suspected`, ruled out/negative), symptom onset date, reporting date, and geographic unit; preferably also admission, outcome, and testing dates.
  - Population denominators by geographic unit (and age group if available).
- **Optional (used automatically when present):**
  - Independent leading indicators (e.g., daily alerts / validated alerts table) for nowcast cross-validation.
  - Contact tracing or transmission-pair data (to estimate empirical serial interval).
  - Intervention supply/rollout tables (e.g., daily vaccinations) and serosurvey data (to inform ascertainment and mechanistic depletion scenarios).
  - Health facility / bed capacity table (to translate forecasts into surge-capacity timelines).
- **Parameters (inferred from data if omitted):**
  - Data cut-off date (default: latest complete date in the extract).
  - Primary short-term forecast horizon (default: **14 days**).
  - Medium-term scenario horizon (default: **28 days**, framed strictly as conditional scenarios, not unconditional forecasts).

## Tools and resources

- **Preferred runtime:** R (`readxl`, `dplyr`, `tidyr`, `mgcv`, `MASS`, `ggplot2`, `patchwork`, `scales`, `jsonlite`, `readr`) or Python (`pandas`, `numpy`, `scipy`, `statsmodels`, `matplotlib`). Check installed packages before writing scripts; never rely on unverified external installs or network access.
- **Reproducibility:** Write modular, relative-path-only scripts (`scripts/01_...`, `scripts/02_...`, `scripts/03_...`) with fixed random seeds. Never hardcode absolute paths or `setwd()`.

## Instructions

1. **Inspect data quality and deduplicate before modelling.**
   - Profile row counts, date ranges, column missingness, and duplicate structure.
   - Perform staged deduplication (exact duplicates, duplicate non-missing IDs, and near-duplicates sharing person/location/onset attributes with randomly blanked cells) by coalescing non-missing values. Report raw vs. deduplicated counts explicitly.
   - *Why:* Unremoved near-duplicates inflate incidence and bias growth rates; randomly blanked cells must never be treated as "zero", "not admitted", or "still active".
   - **Stop and ask the user** if fewer than 30 confirmed cases exist, if >40% of both onset and reporting dates are missing, or if required processed files are absent.

2. **Diagnose surveillance lags and perform delay-adjusted nowcasting.**
   - Inspect reporting delays (`date_reporting - date_onset`) strictly on **untruncated** onset cohorts (follow-up ≥ 95th percentile of delay) so right-truncation does not bias delay estimates downward.
   - Inspect pending/suspected cases by reporting date to distinguish routine testing lag from laboratory backlogs. Allocate expected true cases among pending records using a time-varying test positivity model (e.g., smooth binomial GAM) rather than blindly summing or dropping them.
   - Account for missing onset dates (fractional deconvolution from reporting dates or completeness scaling) and fit a **reporting-triangle nowcast** (e.g., Negative Binomial GAM or Chain-Ladder/NobBS model) with 50% and 95% prediction intervals.
   - Cross-validate the nowcast against any untruncated leading indicator (e.g., excess validated alerts above pre-outbreak baseline, or reporting-date growth).
   - *Why:* Plotting or fitting models to raw right-truncated onset dates creates an artificial collapse in recent days and causes catastrophic underestimation of trajectory.

3. **Estimate core epidemiological parameters from the data first.**
   - Estimate the **serial interval / generation time** from confirmed transmission/contact pairs when available (filter implausible extremes; report sample size, mean, SD, median). Only substitute literature values if data are absent, and cite the source.
   - Estimate time-varying **$R_t$** (e.g., Cori et al. sliding-window Bayesian renewal model) propagating nowcast uncertainty, alongside recent exponential growth rate $r$, doubling time $T_d = \ln(2)/r$, and a test for growth curvature/deceleration.
   - Estimate severity and clinical delays (**hospitalization rate**, **onset-to-admission delay**, **length of stay**, **onset-to-death delay**, and **resolved/delay-adjusted CFR**) on early cohorts with sufficient follow-up, naming denominators and pending-outcome shares explicitly.

4. **Apply horizon-matched, right-sized multi-model forecasting.**
   - Avoid both single-model overconfidence and unidentifiable over-parameterized models. Fit **2–3 structurally distinct, parsimonious models** appropriate to the data:
     - **Short-term (1–14 days, primary operational forecast):**
       1. *Renewal-equation branching process* anchored on recent $R_t$ and empirical serial interval, with Negative Binomial overdispersion and modest $R_t$ random-walk volatility.
       2. *Statistical trend model* (Negative Binomial log-linear or damped-trend GLM/GAM fit to a recent 10–14 day window).
       3. *Mechanistic compartmental model* (e.g., SEIR or SEIRV calibrated by Negative Binomial MLE when population/vaccination data exist) to capture susceptible depletion and ongoing intervention rollout.
       - Combine into an **equal-weight (or backtest-weighted) ensemble** for headline 1–14 day estimates, while showing individual models so decision-makers see where unconstrained growth diverges from depletion-limited trajectories.
     - **Medium-term (15–28 days, scenario projections only):**
       - Never extrapolate unconstrained exponential growth beyond 14 days as a point forecast. Use the calibrated mechanistic model to present **2–3 clearly labelled conditional scenarios** (e.g., Status Quo, Ascertainment/Depletion sensitivity, and an illustrative Transmission-Control scenario such as −20% effective contact rate).
   - Propagate nowcast, parameter, and Negative Binomial observation uncertainty into **median, 50% PI, and 95% PI** for every output.

5. **Run a mandatory retrospective holdout backtest.**
   - Hold out at least one recent, well-observed 7-day window (train on earlier data only) and score every model on **MAE, MAPE, directional bias, and 50%/95% PI coverage**.
   - Use backtest performance transparently when interpreting forward projections (e.g., flag systematic over-prediction if growth is decelerating).

6. **Translate case forecasts into policy-relevant burden and geographic priorities.**
   - **Healthcare demand & mortality:** Convolve projected onset incidence with empirical admission delay, hospitalization rate, length-of-stay survival curve, and onset-to-death delay + delay-adjusted CFR. Compare projected **occupied beds** (including background non-outbreak ILI occupancy where applicable) directly against dedicated outbreak bed capacity and state when capacity is breached. Validate the bed-occupancy convolution against historical observed occupancy first.
   - **Sub-national prioritization:** Generate short-term growth rates, doubling times, and 14-day projections at an operationally stable geographic level (e.g., health zone rather than small, noisy wards). Report population size, vaccination coverage, and alert investigation completeness alongside projections; clearly distinguish reporting-date vs. onset-date totals.

7. **Generate clean figures, machine-readable tables, and a decision-maker brief.**
   - Produce clear, uncluttered figures with shaded right-truncation windows, 95% uncertainty ribbons, capacity threshold lines, and readable labels (visually inspect every figure to confirm no clipped text or overlaps).
   - Write `outputs/forecasting_report.md` opening with a **<2-minute Executive Decision Brief** (data cut-off, headline numbers, capacity alerts, geographic hotspots, and 3–5 concrete, non-prescriptive policy options separating *what the data show* from *actions to consider*).

### Hard rules (never violate)

- **Never describe a right-truncated onset-date drop as a decline.**
- **Never compute vaccine effectiveness from crude observational comparisons** (confounded by time, geography, and post-onset vaccination); treat VE and general-population ascertainment as explicit sensitivity assumptions unless controlled estimates are supplied.
- **Never conflate confirmed/reported cases with total infections**; cite serosurvey or surveillance completeness context.
- **Never give a CFR without its denominator and pending-outcome caveat**, nor bed occupancy without noting proxy-discharge (`date_outcome`) and missingness caveats.
- **Never output personal data** (no names, alert/patient IDs, or identifying single-person rows in any report, table, log, or chart).
- **Never present forecasts without uncertainty intervals** or present 3–4 week projections as unconditional predictions.

## Outputs

Save all outputs under relative paths from the project root:

- **Executive & technical report:** `outputs/forecasting_report.md`
- **Figures (`outputs/figures/`):**
  - `fig1_nowcast_and_rt.png` — Observed vs. nowcasted incidence (with truncation shading and leading-indicator check) + time-varying $R_t$.
  - `fig2_case_forecasts.png` — Multi-model 14-day forecasts and 28-day mechanistic scenarios with 95% PIs.
  - `fig3_hospital_and_deaths.png` — Projected hospital bed occupancy vs. dedicated capacity + daily deaths.
  - `fig4_health_zone_forecasts.png` — Sub-national growth rates, doubling times, and 14-day projections.
- **Machine-readable tables (`outputs/tables/`):** `nowcast_daily.csv`, `rt_daily.csv`, `forecast_summary_table.csv`, `forecast_city_daily.csv`, `forecast_clinical_daily.csv`, `forecast_health_zones_summary.csv`, `backtest_metrics.csv`, and `parameters_and_assumptions.json`.
- **Reproducible scripts (`scripts/`):** Modular analysis scripts executable end-to-end from the project root.
- **Report back to the user** with headline 7- and 14-day estimates (with 95% PIs), backtest accuracy, healthcare capacity status, geographic hotspots, output paths, and key items requiring human review.

## Success criteria

1. **Data & lag integrity:** Line list is deduplicated (counts reconciled and reported), recent onset dates are explicitly delay-adjusted and marked as right-truncated, and nowcast is cross-checked against an untruncated indicator when available.
2. **Methodological rigour & calibration:** At least 2–3 distinct models are compared alongside an ensemble; a retrospective holdout backtest reports MAE/MAPE/bias and 95% PI coverage; all forecasts carry 50% and 95% intervals.
3. **Policy relevance:** Case projections are translated into hospital admissions, bed occupancy vs. capacity, projected deaths, and sub-national growth priorities, led by a concise Executive Decision Brief with data cut-off on page 1.
4. **Scientific honesty & privacy:** Zero personal data (`case_name`, `id`) in any output; no crude observational VE claims; denominators, pending-outcome caveats, bed-proxy caveats, and ascertainment assumptions are stated next to the figures they qualify.
5. **Reproducibility:** All scripts run cleanly from a clean checkout using relative paths only, and every headline figure in the report traces directly to `outputs/tables/`.

## Limitations and human review

**What this skill does not do:**
- Clean unstandardized raw exports (expects processed data with standardized columns).
- Estimate causal vaccine effectiveness from observational surveillance line lists.
- Model ward-to-ward spatial metapopulation mixing or age-structured contact matrices unless explicitly supplied and parameterized.
- Make operational or resource-allocation decisions.

**What a person must verify before policy release:**
- Reconcile deduplicated case totals and data cut-off date against the latest surveillance SitRep.
- Review backtest bias and model divergence (unconstrained vs. depletion-limited trajectories) to judge which scenario best fits current field intelligence.
- Verify modeled hospital bed demand against live facility bed returns and triage capacity before issuing surge directives.
- Check ascertainment ($\rho$), vaccine effectiveness (VE), and severity (CFR) assumptions against any newly released laboratory, serology, or clinical findings.
- Confirm no personally identifiable information or small-cell disclosures appear in any table, chart, or narrative.
