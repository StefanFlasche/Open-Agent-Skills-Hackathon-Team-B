---
name: outbreak-forecast
description: >-
  Generate a calibrated multi-week outbreak forecast and Rt trajectory from
  processed outbreak surveillance data in any tabular or container format
  (CSV, TSV, Parquet, Feather, JSON, Excel, SQLite, DuckDB, RDS, Stata/SPSS,
  ZIP, or mixed-format folders). Automatically adapts model architecture and
  complexity to BOTH what data exists (1 vs W regions, 0 vs A dynamic age
  groups, optional mobility/vaccination/clinical tables) AND what work is
  requested (--scope aggregate|spatial|clinical|policy), choosing the simplest
  justified tier (Tier 0 Renewal/Cori Rt -> Tier 1A Spatial-Only -> Tier 1B
  Dynamic-Age-Only -> Tier 2 Modular WxA SEIR(V)) with zero-leakage hindcasts
  and naive baseline benchmarks. Do not use for standalone clinical severity /
  CFR / IFR estimation without forecasting (use outbreak-severity).
---

# Outbreak Multi-Week Forecast

## Inputs
- **Format-agnostic surveillance data** (`--input <file_or_dir>`, or auto-discovered across workspace data folders, or explicit per-table flags `--linelist`, `--alerts`, `--vaccinations`, `--contacts`, `--serosurvey`, `--facilities`, `--population`, `--mobility`):
  - **Never assume Excel or fixed file/sheet names.** Accepts any format or mixed-format directory: `.csv`, `.csv.gz`, `.tsv`, `.tsv.gz`, `.parquet`, `.feather`, `.json`, `.ndjson`, `.xlsx`/`.xls`, `.sqlite`/`.db`, `.duckdb`, `.rds`/`.rdata`, `.dta`/`.sav`/`.sas7bdat`, or `.zip`.
  - **Required roles**: `linelist`, `alerts`, `population`.
  - **Optional roles** (enriched when present; graceful fallback if absent): `vaccinations`, `contacts`, `serosurvey`, `facilities`, `mobility`. Tables are discovered by filename/table-name synonyms **and** column-signature matching.
  - **Data- & task-driven parsimony (`--scope auto|aggregate|spatial|clinical|policy`, `--model-tier auto|renewal|spatial_only|age_only|metapop`)**: Never assume 30 regions, 4 fixed age groups, mobility, or vaccination! Profiles available dimensions (`n_regions`, dynamic `n_age_groups` inferred from data, `has_mobility`, `has_vacc`, `has_hospital`) into `data_capabilities.csv` and picks the simplest justified tier:
    - **Tier 0 (`Renewal + Cori Rt`)**: chosen when `--scope aggregate` (even on multi-region data!), single-region without age, or aggregate daily counts only.
    - **Tier 1A (`Spatial-Only SEIR`, $W \times 1$)**: chosen when $W > 1$ regions exist without age stratification (no fabricated age groups).
    - **Tier 1B (`Dynamic-Age SEIR`, $1 \times A$)**: chosen when 1 region exists with $A$ dynamic age bands (any age scheme; no fabricated mobility).
    - **Tier 2 (`Modular $W \times A$ SEIR(V)`)**: chosen ONLY when $W > 1$ regions AND $A > 1$ age groups exist AND `--scope` requires spatial/age/clinical/policy projections—benchmarked head-to-head against Renewal & naive baselines with **strictly zero-leakage hindcasts**.
  - **Checks are capability- & tier-adaptive**: Non-applicable checks report `SKIP [N/A]` instead of failing falsely.
- **Optional**:
  - `--scope`: `auto` (default), `aggregate` (forces parsimonious Tier 0), `spatial`, `clinical`, or `policy`.
  - `--model-tier`: `auto` (default, parsimony-first), `renewal` (Tier 0), `spatial_only` (Tier 1A), `age_only` (Tier 1B), or `metapop` (Tier 2).
  - `--rt-methods`: `both` (default: runs BOTH Cori et al. 2013 AND EpiNow2 GP-Renewal alongside the primary model), `cori`, or `epinow2`.
  - `--epinow2-backend`: `auto` (default: uses native `EpiNow2::epinow` Stan HMC when installed, otherwise falls back transparently to faithful R Matérn-3/2 GP-Renewal Laplace), `native`, or `laplace`.
  - `--horizon`: Forecast horizon in days (default: `28`, i.e., 4 weeks).
  - `--cutoff`: Data cut-off date `YYYY-MM-DD` (default: latest date in `alerts`).
  - `--output-dir`: Relative directory for outputs (default: `outputs/forecast`).
  - `--seed`: Random seed (default: `20260429`).

## Tools and resources
- **R packages** (offline-capable): `data.table`, `dplyr`, `tidyr`, `lubridate`, `ggplot2`, `scales`, `survival`, `numDeriv`, `MASS`, `grid` (plus optional format readers `readxl`, `jsonlite`, `haven`, `arrow`, `duckdb`, `RSQLite`, or Python `sqlite3`/`pyarrow` bridge handled automatically by `load_surveillance_data.R`).
- **Bundled reference implementation & checker** (relative paths only):
  - `.agents/skills/outbreak-forecast/scripts/load_surveillance_data.R` — universal multi-format discovery & normalization loader.
  - `.agents/skills/outbreak-forecast/scripts/estimate_rt_methods.R` — dual Cori (2013) + EpiNow2 (GP-Renewal) $R_t$ estimation helper (native package support + offline analytical/Laplace fallbacks).
  - `.agents/skills/outbreak-forecast/scripts/run_forecast.R` — complete parameterized reference implementation (logs every modeling assumption to `outputs/modeling_assumptions.csv` and `modeling_assumptions.md`).
  - `.agents/skills/outbreak-forecast/scripts/check_forecast.R` — automated 12-criterion verification gate.
- **Bundled blueprint & template**:
  - `.agents/skills/outbreak-forecast/references/implementation_blueprint.md` — exact equations, discretization calibration, and bug traps so any model can verify or re-implement every step cleanly.
  - `.agents/skills/outbreak-forecast/assets/report_template.md` — structured report skeleton.

## Instructions

### Phase 1 — Format-Agnostic Data Discovery & Exploratory Checks (before modeling)
1. **Discover all available files/formats, inspect schema, dates, and privacy columns.** Never assume a single `.xlsx` file or identical filenames—scan for CSV, TSV, Parquet, Feather, JSON/NDJSON, Excel, SQLite/DuckDB, RDS/RData, Stata/SPSS, or ZIP archives, map tables to canonical roles via synonyms + column signatures (`load_surveillance_data.R`), normalize empty strings (`""` → `NA`) and booleans (`0/1` → `TRUE/FALSE`), infer `T_CUTOFF = max(alerts$date)`, and flag personal-data columns (`case_name`, `from`, `to`, `contact_name`, `named_by`, `id`) so they are **never** printed or exported. *Stop and tell the user* if `alerts` has fewer than 14 days or `< 20` confirmed cases.
2. **Check for partial duplicates.** Compare raw `linelist` row count against exact deduplication and staged 7-key union-find deduplication (required when ~5% random cell blanking makes duplicate rows non-identical). Always collapse only multi-row groups (`grp_n > 1`) for speed.
3. **Check right-truncation & reporting delay.** Never fit a forecast to raw onset-date counts in the last 7–10 days (they plummet due to reporting/testing delay). Compare daily onset counts against reporting-date counts and un-truncated `alerts$validated` (minus pre-outbreak baseline), cross-checking alignment via a reporting-test triangle nowcast.
4. **Estimate natural history & mixing from the data (never guess):**
   - **Serial interval**: link uniquely-named `contacts[was_case == TRUE]` to `linelist` using un-truncated earlier pairs (`onset_from <= cutoff - 16d`); save the empirical discrete PMF.
   - **Incubation period**: interval-censored Gamma MLE on `[max(0, onset - last_contact), onset - first_contact]`.
   - **Age & spatial mixing**: check empirical contact-by-age shares against population age shares (proportionate mixing + age-specific susceptibility vs assortative mixing), and check whether `mobility` captures *outside-household* contacts only (requiring a fitted household mixing weight $1 - \alpha_{\text{mob}}$).
   - **Causal vaccine effectiveness (VE)**: classify `date_vaccination > date_onset` as **unvaccinated at onset** (avoiding post-illness deferral bias), adjust for calendar day + ward + age (unconditional GLM + exact Mantel-Haenszel + contacts cohort — never `clogit(method="exact")` on large strata), and inspect the lag profile to confirm ~14d pre-infection (~18d pre-onset) immunity onset.
   - **Ascertainment & finite-population turnover**: compute Rogan-Gladen serosurvey prevalence (verifying empirical sensitivity $\ge 14$d post-onset) and cross-area deceleration (`r_late ~ cum_attack_rate + vacc_lag14`). If `(daily cases / ascertainment)` is large enough to deplete susceptibles within the forecast horizon, a finite-population mechanistic model is mandatory (naive exponential/ARIMA extrapolation will overshoot population).

### Phase 2 — Model Implementation & Execution
5. **Read `references/implementation_blueprint.md`**, then run (or adapt) the spatial-age SEIRV pipeline from the project root:
   ```bash
   Rscript .agents/skills/outbreak-forecast/scripts/run_forecast.R \
     --input <file_or_directory_any_format> \
     --output-dir <output_dir> \
     --horizon 28
   ```
   *(Or pass individual files in any format via `--linelist cases.parquet --alerts alerts.csv --population pop.tsv ...`.)*
   The model uses `dt = 0.25` (4 substeps/day) with exact discrete Erlang-2 probabilities, blended mobility $M_{\text{eff}} = (1-\alpha_{\text{mob}})I + \alpha_{\text{mob}}M_{\text{raw}}$, reactive vaccinations (14-day lag + proportional future supply), a 9-parameter joint Bayesian posterior (MAP → Hessian → SNIS with RW-MH MCMC fallback), exact next-generation matrix $R_t$, delay-adjusted clinical convolutions (onset→reporting, admissions, outbreak beds including non-case occupancy & referral routing, deaths), 14-day & 7-day hindcasts, a finite-pool empirical-SI renewal benchmark, and ascertainment / generation-time / vaccination scenarios.

### Phase 3 — Diagnostic & Visual Self-Audit
6. **Check stop conditions in `<output_dir>/outputs/run_metadata.csv`.** *Stop and alert the user* if `map_converged != 0`, `ess < 100`, cut-off predicted onset cases deviate `> 20%` from observed excess validated alerts, or 14-day hindcast `MAPE > 40%`.
7. **Inspect all 7 CSVs and visually inspect all 4 PNGs** (checking for overlapping text/error bars, clipped axes, or unrealistic trends).

### Phase 4 — Report Writing & Automated Verification Gate
8. **Write `<output_dir>/forecast_report_<cutoff>.md`** using `assets/report_template.md`, copying numbers **exclusively** from the CSVs. Always explain the reporting-delay drop in recent onset counts, distinguish confirmed cases from true infections, and note why modeled current bed occupancy can exceed line-list-only occupancy (onset-to-admission is faster than onset-to-reporting).
9. **Run the automated 10-criterion checker** and fix any `FAIL` until all 10 criteria `PASS`:
   ```bash
   Rscript .agents/skills/outbreak-forecast/scripts/check_forecast.R \
     --input <file_or_directory_any_format> \
     --output-dir <output_dir> \
     --report <output_dir>/forecast_report_<cutoff>.md
   ```
10. **Present a concise executive summary** with weekly & total forecasts (95% PIs), peak date, bed-surge warning, validation metrics, key caveats, and relative links to all deliverables.
11. **Optional meta-audit & wiki publication**:
    - Run the `modeling-audit` meta-skill (`node .agents/skills/modeling-audit/scripts/audit_modeling.mjs --output-dir <output_dir> --scripts .agents/skills/outbreak-forecast/scripts/run_forecast.R --report <output_dir>/forecast_report_<cutoff>.md`) to certify zero temporal leakage, anti-cheating, calibration honesty, and parsimony.
    - If a markdown wiki exists in the workspace (e.g., `Documentation/Home.md` or a user-specified `--wiki-root`) and `.agents/skills/wiki-publisher/` is installed, publish the verified report, figures, and aggregate CSVs via the separate `wiki-publisher` skill (skip cleanly when no wiki is present):
    ```bash
    node .agents/skills/wiki-publisher/scripts/publish_to_wiki.mjs \
      --mode analysis --wiki-root Documentation --section Analyses \
      --page Outbreak-Forecast --source-dir <output_dir> \
      --report <output_dir>/forecast_report_<cutoff>.md \
      --skill outbreak-forecast --status Completed
    node .agents/skills/wiki-publisher/scripts/check_wiki.mjs --wiki-root Documentation
    ```

## Outputs
Saved under `<output_dir>/`:
- `outputs/`: `daily_city_forecast.csv`, `weekly_city_forecast.csv`, `parameter_estimates.csv`, `sensitivity_and_scenarios.csv`, `forecast_benchmarks.csv`, `rt_comparison.csv`, `data_capabilities.csv`, `modeling_choices.csv`, `modeling_assumptions.csv`, `run_metadata.csv` (plus `health_zone_forecast.csv`, `ward_forecast.csv`, `age_group_forecast.csv` when spatial/age data exist).
- `figures/` (300 DPI PNG): `fig1_city_forecast_cases_rt.png`, `fig2_clinical_burden_beds_deaths.png`, `fig3_health_zones_and_wards.png`, `fig4_diagnostics_backtest_sensitivity.png`.
- `forecast_report_<cutoff>.md`, `modeling_assumptions.md`, and `verification_summary.csv`.

## Success criteria
All 12 criteria are enforced automatically by `scripts/check_forecast.R`:
1. **Data integrity & deduplication**: Staged 7-key deduplication applied and documented; all 9 CSVs (including `forecast_benchmarks.csv`) exist with zero `NA`/`NaN`/`Inf`/negative forecast values.
2. **Empirical parameter estimation**: Serial interval, delays, delay-adjusted CFR/CHR, causal VE ($\ge 18$d), and serosurvey context all estimated from the data in `parameter_estimates.csv`.
3. **No reporting-delay decline fallacy**: Report states the cut-off date in the header, bases current trend on un-truncated `alerts`, and flags the incomplete onset window.
4. **Posterior convergence & historical calibration**: `map_converged == 0`, posterior `ESS >= 150`, cut-off predicted onset cases within `±15%` of observed excess validated alerts, and cumulative predicted deaths within `±35%` of blanking-adjusted observed deaths.
5. **Exact $R_t$ trajectory**: Daily $R_t$ with finite positive 95% CrIs computed across observed and forecast periods in `daily_city_forecast.csv`.
6. **Out-of-sample hindcast & proper scoring**: 14-day hindcast `MAPE <= 25%`, `95% PI coverage >= 70%`, and finite proper probabilistic scores (`WIS`, `CRPS`, `RMSE`, `sMAPE`, `RMSLE`) in `forecast_benchmarks.csv`.
7. **Benchmark & sensitivity completeness**: Non-degenerate secondary renewal benchmark (`cases_4wk > 0`), ascertainment $\rho$ sensitivity ($\ge 3$ levels), and vaccination policy scenarios ($\ge 3$, including no-vaccination counterfactual) present.
8. **Clinical burden, uncertainty & caveats**: 50%/95% PIs reported for onset cases, reporting-date cases, infections, admissions, outbreak beds vs designated capacity (with live bed-return caveat), delay-adjusted deaths, and $R_t$.
9. **Visual artifacts valid**: All 4 PNG figures exist and are non-empty (`> 50 KB` each).
10. **Zero personal data**: Automated scan finds `0` names and `0` record IDs from `linelist`/`contacts` in all CSVs and the report.
11. **Probabilistic & point skill beats naive baselines**: On the 14-day held-out hindcast in `forecast_benchmarks.csv`, the primary SEIRV model strictly beats all 3 naive baselines (**Naive Flat Persistence**, **Naive Log-Linear Extrapolation**, and **Naive Raw-Onset Trend [Delay Trap]**) on BOTH `WIS` (`rel_wis < 1.0` vs all 3, and `< 0.70` vs Persistence and Raw-Onset) and `MAE`.
12. **Spatial skill beats naive uniform allocation**: On 14-day held-out ward totals, the spatial SEIRV model achieves ward rank correlation `Spearman >= 0.75` and strictly lower ward-level `MAE` than a naive population-proportional uniform baseline (`spatial_mae_skill > 0`).

## Limitations and human review
- **Known limits**: City-wide infection ascertainment ($\rho$) dominates peak-height uncertainty; projections assume no new NPIs or abrupt behavioral shifts, constant alert investigation rates, and fixed daily vaccine supply under a 1-dose schedule; bed occupancy uses clinical `date_outcome` rather than physical discharge dates.
- **Human must check before release**: Verify current bed occupancy against live hospital bed returns; confirm upcoming vaccine supply or NPI changes; review small-population wards (`< 10,000` residents) cautiously; confirm zero identifying details appear anywhere.
