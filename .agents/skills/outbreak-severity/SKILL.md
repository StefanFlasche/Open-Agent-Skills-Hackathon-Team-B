---
name: outbreak-severity
description: Estimate clinical severity indicators from processed outbreak surveillance data in any tabular or container format (CSV, TSV, Parquet, Feather, JSON, Excel, SQLite, DuckDB, RDS, Stata/SPSS, ZIP, or mixed-format folders)—Case Fatality Ratio (CFR), Infection Fatality Ratio (IFR), Case Hospitalization Ratio (CHR), Infection Hospitalization Ratio (IHR), Hospital Fatality Ratio (HFR), non-hospitalized CFR, clinical progression delays/LOS, U-shaped age severity curves, multivariable risk factors, and causal vaccine effectiveness against hospitalized disease—adjusting for right-truncation and random outcome blanking. Use when asked for severity estimates, CFR, IFR, hospitalization rates, hospital mortality, length of stay, or clinical risk factors from processed outbreak data. Do not use for multi-week incidence forecasting (use outbreak-forecast).
---

# Outbreak Severity Estimation

Estimate the full clinical severity pyramid (**IFR → IHR → CHR → CFR → HFR → non-hospitalized CFR**), right-truncation-adjusted clinical progression delays, continuous age-severity curves, multivariable risk factors, and causal vaccine effectiveness against severe (hospitalized) disease from processed outbreak surveillance data in **any tabular or container format**.

This skill is structured as a **Check → Implement → Verify** guide so any model can independently discover and inspect surveillance data (whether Excel, CSV, TSV, Parquet, Feather, JSON, SQLite, DuckDB, RDS, Stata/SPSS, ZIP, or mixed-format folders), build every estimator without falling into common right-truncation or missingness traps, and prove completion against 10 objective pass/fail criteria.

---

## Inputs & Prerequisites

- **Format-agnostic surveillance data** (`--input <file_or_dir>`, auto-discovered across workspace data folders, or explicit per-table flags `--linelist`, `--alerts`, `--contacts`, `--serosurvey`, `--population`, `--facilities`):
  - **Never assume Excel or fixed file/sheet names.** Accepts `.csv`, `.csv.gz`, `.tsv`, `.tsv.gz`, `.parquet`, `.feather`, `.json`, `.ndjson`, `.xlsx`/`.xls`, `.sqlite`/`.db`, `.duckdb`, `.rds`/`.rdata`, `.dta`/`.sav`/`.sas7bdat`, `.zip`, or directories containing mixed formats.
  - **Required**: `linelist` (discovered via filename synonyms or column signature).
  - **Optional** (automatically enrich cut-off, IFR/IHR ceiling, and hospital-tier HFR when present; degrade gracefully if absent): `alerts`, `contacts`, `serosurvey`, `population`, `facilities`.
- **Optional ascertainment file**: A `parameter_estimates.csv` from a companion transmission model (containing an `ascertainment (rho)` row) to anchor IFR/IHR. If absent, the pipeline falls back to a serosurvey-anchored prior ($\rho = 35\%$ [20–50%]) and always outputs a full IFR/IHR sensitivity grid.
- **Runtime**: `Rscript` with `data.table`, `dplyr`, `lubridate`, `survival`, `mgcv`, `ggplot2`, `scales`, `numDeriv`, `MASS`, `grid` (plus optional format readers `readxl`, `jsonlite`, `haven`, `arrow`, `duckdb`, `RSQLite`, or Python `sqlite3`/`pyarrow` bridge handled automatically by `scripts/load_surveillance_data.R`).
- **Data-availability-agnostic & capability-adaptive**: Profiles available columns/tables into `outputs/data_capabilities.csv` and logs all modeling decisions in `outputs/modeling_choices.csv`. Runs cleanly even on a bare `date_onset, outcome, date_outcome` line list (skipping absent dimensions as `SKIP [N/A]` in `check_severity.R` rather than failing falsely).
- **Privacy invariant**: Never print, log, or export personal identifiers (`case_name`, `from`, `to`, `contact_name`, `named_by`, or `id`) anywhere in CSVs, stdout, logs, figures, or reports.

---

## Phase 1: Format-Agnostic Data Discovery & Mandatory Checks (Before Modeling)

Never assume `.xlsx` or exact file/sheet names. First discover all data files in the workspace (`scripts/load_surveillance_data.R` handles synonym + column-signature mapping, empty-string `""` → `NA` normalization, and SQLite `0/1` boolean normalization), then verify these **7 empirical data properties** before computing any severity ratio:

1. **Duplicate records with partial missingness**: Check for exact ID/name duplicates and multi-field compatible partial duplicates (rows sharing $\ge 6$ non-missing fields with zero conflicts). Run union-find deduplication and collapse only multi-row clusters (`grp_n > 1`) before counting cases, admissions, or deaths.
2. **Audit `case_type` and deaths separately**: Tabulate `case_type` (`Confirmed case`, `Suspected case`, `Not a case`) and count deaths in each category. Never fold `"Not a case"` (test-negative background illness) deaths into outbreak CFR, and reconcile confirmed vs suspected deaths explicitly.
3. **Measure random outcome blanking**: Among confirmed cases with a recorded `date_outcome` (i.e., known resolved), compute the fraction whose `outcome` column is `NA`: $p_{\text{blank,out}} = P(\text{outcome is NA} \mid \text{date\_outcome not NA})$. Also measure the symmetric blanking of `date_outcome` given `outcome` is present, and check whether blanking is MCAR across onset weeks, age, and hospital status.
4. **Compare `hospital` vs `date_admission` missingness**: Check whether `hospital` has near-zero blanking while `date_admission` is missing for a large share of hospitalized cases. **Always use `!is.na(hospital)`** to define hospitalization status for CHR and HFR, and use `date_admission` only for onset-to-admission / admission-to-outcome delay intervals.
5. **Check right-truncation & recovery-vs-death speed**: Compare onset-to-death vs onset-to-recovery intervals and check how many recent confirmed cases still have `outcome = NA`. Verify why both naive estimators (`deaths / all confirmed` and `deaths / resolved`) are downward-biased when recovery finishes faster than death and outcomes are randomly blanked.
6. **Check `serosurvey` × `contacts` linkage**: Link `serosurvey` to `contacts` (`contact_name == to`, `named_by == from`), apply Rogan-Gladen test-accuracy correction ($Se = 0.873$, $Sp = 0.989$), and compute the contact-cohort ascertainment ceiling $\rho_{\text{sero}}$ so IFR/IHR sensitivity bounds are empirically anchored.
7. **Check vaccination timing**: Among confirmed cases and test-negative controls, verify how many have `date_vaccination > date_onset` (post-illness vaccination). Never drop them or treat them as vaccinated at onset—classify them as unvaccinated at onset to avoid immortal-time / deferral bias.

---

## Phase 2: Implementation Blueprint

Read [`references/implementation_blueprint.md`](references/implementation_blueprint.md) for exact equations, R implementation patterns, and every numerical/statistical trap to avoid.

### 2.1 Reference Implementation (Fast Path)

Run the bundled parameterized pipeline (completes in ~8–15 seconds):

```bash
Rscript .agents/skills/outbreak-severity/scripts/run_severity.R \
  --input path/to/data_dir_or_file \
  --output-dir outputs/severity \
  --ascertainment-file outputs/forecast/outputs/parameter_estimates.csv
```

Accepted `--input` examples: a mixed-format folder (`data/processed/`), a Parquet/CSV/TSV/JSON/RDS/Stata file (auto-discovers sibling tables in the same folder), a SQLite/DuckDB database (`outbreak.sqlite`), a `.zip` archive, or an Excel workbook (`.xlsx`). You can also override any individual table via `--linelist`, `--alerts`, `--contacts`, `--serosurvey`, `--population`, or `--facilities`. Optional flags: `--cutoff YYYY-MM-DD`, `--seed 20260429`.

### 2.2 Core Analytical Components

1. **Right-truncation-adjusted delay distributions**:
   - Fit truncated **Gamma**, **Weibull**, and **Lognormal** MLEs (truncation bound $T_{\text{end}} - t_{\text{start}} + 0.5$) for 5 clinical intervals: `Onset → Admission`, `Onset → Death`, `Onset → Recovery`, `Admission → Death`, and `Admission → Recovery (LOS)`.
   - Use **Nelder-Mead warm-start → BFGS → `numDeriv::hessian`** (never rely on raw BFGS finite-difference Hessians, which can be singular on truncated log-likelihoods). Select best family by AIC.
2. **Delay + Blanking-Adjusted Primary Estimators**:
   - **CHR**: $\widehat{\text{CHR}} = H_{\text{obs}} / \sum_i F_{\text{OA}}(T_{\text{end}} - t_i + 0.5)$ using `!is.na(hospital)` (0% blanking).
   - **CFR**: $\widehat{\text{CFR}} = \frac{D_{\text{obs}} / (1 - p_{\text{blank,out}})}{\sum_i F_{\text{OD}}(T_{\text{end}} - t_i + 0.5)}$. Compute 95% CIs via **1,000-draw joint parametric bootstrap** propagating delay-parameter uncertainty, blanking-rate uncertainty, and binomial mortality variance together.
   - **HFR & Non-Hospitalized CFR**: Apply the same delay + blanking adjustment separately to admitted confirmed cases (`!is.na(hospital)`) and non-admitted confirmed cases (`is.na(hospital)`). Cross-check HFR using `Admission → Death` (Weibull).
3. **Non-Parametric & Cohort Cross-Validation (Mandatory)**:
   - Fit **IPW Aalen-Johansen** competing-risks cumulative incidence (`survival::survfit(Surv(time, status) ~ 1)`), excluding blank-outcome resolved cases and weighting known resolved cases by $w = 1 / (1 - p_{\text{blank,out}})$ while pending cases keep $w = 1$.
   - Compare against Gamma, Weibull, Lognormal delay-adjusted CFR, unweighted Aalen-Johansen, complete early cohorts ($\ge 20$d and $\ge 16$d follow-up), and both biased naive ratios.
4. **Infection-Level Severity (IFR & IHR) + Sensitivity Grid**:
   - Propagate ascertainment $\rho$ (from companion forecast posterior or serosurvey-anchored prior) $\times$ bootstrap CFR/CHR draws (2,000 Monte Carlo draws) to estimate **IFR** and **IHR** with 95% CrIs.
   - Output a full 2D sensitivity grid (`ifr_ihr_sensitivity.csv`) across ascertainment $\rho \in [0.15, \rho_{\text{sero}}]$ and fatal-case capture rate $c_{\text{fatal}} \in \{1.0, 0.9, 0.8\}$.
5. **Age-Specific & Continuous U-Shaped Severity Curves**:
   - Compute stratified CHR, CFR, HFR, IHR, and IFR across standard bands (`0-4`, `5-14`, `15-64`, `65+`, `Unknown`) and fine age bands (`1-2` through `75+`).
   - Fit smooth logistic GAMs (`mgcv::gam(..., s(age, k=10), method="REML")`) for continuous CHR and CFR (using `offset(log(F_od))` + blanking weight for CFR) to capture U-shaped pediatric + geriatric risk.
6. **Multivariable Risk Factors & Causal Vaccine Effectiveness**:
   - Fit multivariable logistic regressions for CHR and CFR (sex, age group, health zone, calendar period, hospital tier for HFR) and report adjusted ORs/RRs with 95% CIs and p-values.
   - Estimate **causal VE against hospitalized disease** via **Hospitalized Test-Negative Design (TND)** (`hospitalized confirmed` vs `non-cases`, vaccinated $\ge 18$d before onset vs unvaccinated at onset, including `date_vaccination > date_onset` in the reference group), adjusted for age group, sex, health zone, and onset week.
7. **Figures & Written Report**:
   - Generate 3 publication-quality 300 DPI PNG figures: (1) CFR estimator comparison + IPW Aalen-Johansen competing-risks curves, (2) continuous U-shaped age-severity GAM curves + fine-band points, (3) clinical progression delays, multivariable risk-factor forest plot, and IFR/IHR sensitivity curves.
   - Populate the executive report using [`assets/report_template.md`](assets/report_template.md).

---

## Phase 3: Objective Success Criteria (12 Pass/Fail Gates)

A severity analysis is **complete and accepted** ONLY when **all 12 criteria** pass. Verify automatically via:

```bash
Rscript .agents/skills/outbreak-severity/scripts/check_severity.R \
  --output-dir outputs/severity \
  --report outputs/severity/severity_report.md
```

| # | Criterion | Pass Condition |
|---|---|---|
| **S1** | **Required Artifacts Present** | All 11 CSVs (including `severity_benchmarks.csv`, `data_capabilities.csv`, `modeling_choices.csv`, `modeling_assumptions.csv`), `modeling_assumptions.md`, and 3 PNGs (`fig1`–`fig3`) exist and are non-empty. |
| **S2** | **Zero PII Leakage** | Zero personal identifiers (`case_name`, `from`, `to`, `contact_name`, `named_by`, or `id` columns/values) appear in any CSV or markdown report. |
| **S3** | **Full Severity Pyramid & Internal Ordering** | Primary estimates exist for IFR, IHR, CHR, CFR, HFR, and non-hospitalized CFR, with valid 95% CIs (`lo <= est <= hi`) and consistent ordering: `IFR <= CFR`, `IHR <= CHR`, `HFR > CFR > non-hosp CFR`. |
| **S4** | **Naive Bias & Right-Truncation / Blanking Audit** | Both biased naive CFRs are explicitly reported and are strictly lower than the primary delay+blanking-adjusted CFR; `run_metadata.csv` logs `p_blank_out_pct` and `merged_rows`. |
| **S5** | **Cross-Estimator Convergence** | Primary Gamma delay+blanking-adjusted CFR agrees with IPW Aalen-Johansen competing-risks CFR within **$\le 1.0$ percentage point**, and Weibull/Lognormal sensitivity CFRs are finite and consistent. |
| **S6** | **Clinical Progression Delays Complete** | All 5 clinical intervals (`Onset->Admission`, `Onset->Death`, `Onset->Recovery`, `Admission->Death`, `Admission->Recovery`) have finite RT-adjusted Gamma, Weibull, and Lognormal fits with AIC selection, and `Onset->Death` mean > `Onset->Recovery` mean (confirming slower death tail). |
| **S7** | **Age-Specific & GAM Convergence** | `severity_by_age.csv` covers all 4 standard age bands (`0-4`, `5-14`, `15-64`, `65+`) plus fine bands, shows elevated pediatric/geriatric risk vs young adults, and both continuous age GAMs converged (`gam_chr_converged == TRUE`, `gam_cfr_converged == TRUE`). |
| **S8** | **Death Reconciliation Clean (Zero Row Recycling)** | `non_case_and_suspected_deaths_reconciliation.csv` has exactly 2 rows in `Confirmed deaths by hospitalization status` (`Hospitalized` and `Not hospitalized`, summing to `deaths_confirmed`) and separates `"Not a case"` deaths from outbreak deaths. |
| **S9** | **IFR/IHR Sensitivity Grid & Causal TND VE** | `ifr_ihr_sensitivity.csv` spans $\ge 10$ rows across ascertainment $\rho$ and fatal-capture scenarios; `severity_stratified_risk_factors.csv` includes multivariable CHR/CFR/HFR models (`Age group`, `Sex`, `Health zone`) and a finite Hospitalized TND VE estimate ($\ge 18$d before onset). |
| **S10** | **Visual & Report Integrity** | All 3 PNGs are $> 40$ KB (inspect visually for zero clipped or overlapping labels), and if `--report` is provided, the markdown report contains zero unresolved `{{...}}` placeholders and cites the exact primary CFR, CHR, HFR, and IFR. |
| **S11** | **Naive-vs-Calibrated Bias Audit** | `severity_benchmarks.csv` quantifies all calibrated-vs-naive baselines (CFR vs naive all & resolved, CHR vs `date_admission`, HFR vs naive all-admitted, RT-adjusted Onset→Death vs naive sample mean, staged vs exact dedup) and confirms each calibrated estimator removes the expected downward/truncation bias. |
| **S12** | **Non-Linear Age GAM & Causal VE Beat Naive** | U-shaped age GAM strictly beats naive linear-age GLM (`delta_AIC_CHR < -10`, `delta_AIC_CFR < -2`), and causal Hospitalized TND VE ($\ge 18$d) strictly beats confounded crude line-list VE. |

---

## Phase 4: Visual Self-Check Before Delivery

After `check_severity.R` exits with code `0` (**10/10 PASS**), open `fig1`–`fig3` visually and verify:
- Forest-plot CI text labels do not collide with error bars or plot borders.
- Secondary axis ticks (competing-risks death vs recovery CIF) and legend keys are readable.
- U-shaped GAM ribbons stay within `[0%, 100%]` and fine-band point labels do not overlap.

---

## Phase 5: Optional Meta-Audit & Wiki Publication

1. Run the `modeling-audit` meta-skill (`node .agents/skills/modeling-audit/scripts/audit_modeling.mjs --output-dir <output_dir> --scripts .agents/skills/outbreak-severity/scripts/run_severity.R --report <output_dir>/severity_report_<cutoff>.md`) to certify anti-cheating, calibration honesty, parsimony, and zero PII.
2. If a markdown wiki exists in the workspace (e.g., `Documentation/Home.md` or a user-specified `--wiki-root`) and `.agents/skills/wiki-publisher/` is installed, publish the verified severity report, figures, and aggregate CSVs via the separate `wiki-publisher` skill (skip cleanly when no wiki is present):

```bash
node .agents/skills/wiki-publisher/scripts/publish_to_wiki.mjs \
  --mode analysis --wiki-root Documentation --section Analyses \
  --page Clinical-Severity --source-dir <output_dir> \
  --report <output_dir>/severity_report_<cutoff>.md \
  --skill outbreak-severity --status Completed
node .agents/skills/wiki-publisher/scripts/check_wiki.mjs --wiki-root Documentation
```
