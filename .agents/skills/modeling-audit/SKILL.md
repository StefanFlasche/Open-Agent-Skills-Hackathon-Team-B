---
name: modeling-audit
description: Meta-skill that audits any epidemiological or statistical modeling pipeline (code, outputs, benchmarks, and written reports) for scientific integrity, anti-data-leakage (temporal split hygiene), anti-cheating (real estimation vs hardcoded answers), calibration honesty (anti-gaming sharpness + coverage), parsimony (complex models justified over simpler & naive baselines), data-availability honesty, prose-to-artifact traceability, and zero PII leakage. Use when asked to audit, stress-test, validate, or verify a modeling workflow, check for leakage or overfitting, review modeling choices, or certify that estimates are honest and reproducible.
---

# Modeling Process Integrity Audit (`modeling-audit` Meta-Skill)

Audit **any** outbreak or statistical modeling pipeline (`outbreak-forecast`, `outbreak-severity`, or any future domain skill) across both **source code** and **generated artifacts** to prove that:
1. **No data leaked** from future held-out periods into hindcasts, priors, baselines, covariates, or optimizer warm-starts.
2. **No cheating occurred** — parameters are genuinely estimated from input data (zero hardcoded scenario answers, location names, or cut-off dates).
3. **Complexity is justified (parsimony first)** — simpler mechanistic/linear/naive baselines were evaluated honestly, and any horizon where a simpler model matches or beats the complex model is disclosed transparently.
4. **Data availability is respected honestly** — absent dimensions (single region, missing age, missing mobility/vacc/hospital) degrade cleanly without fabricating structure, and non-applicable checks are marked `SKIP [N/A]`.
5. **Calibration is honest** — interval coverage is not gamed with absurdly wide intervals (`sharpness_rel95` bounded), and prose numbers trace back to generated CSVs with zero PII leakage.

---

## Inputs & Prerequisites

- `--output-dir`: Directory containing model `outputs/` CSVs (e.g., `outputs/forecast`, `outputs/severity`, or any model output directory).
- `--scripts` (recommended): Comma-separated path(s) to the modeling script(s) for static anti-leakage & anti-cheating inspection.
- `--report` (optional): Path to the written markdown report for prose-to-artifact traceability.
- `--task` (optional): `auto` (default), `forecast`, `nowcast`, `severity`, or `generic`.
- **Runtime**: Zero-dependency **Node.js** (`node >= 18`, using only `node:fs` and `node:path`).

---

## Phase 1: Automated 12-Gate Integrity Audit (`M1–M12`)

Run the bundled meta-auditor:

```bash
node .agents/skills/modeling-audit/scripts/audit_modeling.mjs \
  --output-dir <model_output_dir> \
  --scripts <path/to/model_script.R> \
  --report <path/to/report.md> \
  --task auto
```

| # | Gate | What It Enforces |
|---|---|---|
| **M1** | **Data Capability Honesty** | `outputs/data_capabilities.csv` exists, declares actual available dimensions (`n_regions`, `has_age`, `has_mobility`, `has_vacc`, `has_hospital`, `has_alerts`, `model_tier_selected`), and matches the model tier without fabricating absent dimensions. |
| **M2** | **Explicit Choices & Assumptions Register** | `outputs/modeling_choices.csv` ($\ge 5$ rows + parsimony), `outputs/modeling_assumptions.csv` ($\ge 8$ rows with exact 9-column schema), and `modeling_assumptions.md` all exist and flag items requiring human review. |
| **M3** | **Anti-Data-Leakage (Static Code Audit)** | Scans `--scripts` hindcast/backtest blocks for temporal leakage: no warm-starting `optim()` from full-data `par_map`, no un-sliced full-horizon `v_eff_base` past `T_hc`, explicit `<= cutoff_date` / `<= T_hc` slicing of covariates/alerts/vaccinations, and no training on held-out dates (`SKIP [N/A]` for cross-sectional scripts without hindcasts). |
| **M4** | **Anti-Cheating / No Hardcoded Answers** | Scans `--scripts` for hardcoded scenario names, locations, pathogens, fixed cut-off dates, or absolute paths (`/Users/`, `setwd(`). |
| **M5** | **Optimization & Estimation Integrity** | Verifies convergence flags (`map_converged == 0`, `ess >= 150`, `renewal_converged == 0`, or `gam_*_converged == TRUE`) in `run_metadata.csv`. |
| **M6** | **Out-of-Sample & Dual-Rt Cross-Check** | Forecast: finite `WIS`, `CRPS`, `RMSLE`, `50%/80%/95% PI` in `forecast_benchmarks.csv` AND `outputs/rt_comparison.csv` containing both Cori and EpiNow2 finite positive $R_t$ estimates ($\ge 7$ observed days). Severity: $\ge 2$ independent adjusted CFR frameworks agreeing within $\le 1.0$ pp. |
| **M7** | **Calibration Honesty (Anti-Gaming)** | Forecast: `cov95_pct >= 70%`, `cov95_pct >= cov50_pct`, AND honest sharpness (`sharpness_rel95 <= 2.5` — rejects bloated intervals). Severity: primary CFR 95% CI width is positive (`> 0.05` pp) and informative (`< 15` pp). |
| **M8** | **Genuine Skill Over Naive Baselines** | Primary model strictly beats all applicable naive baselines (`WIS` & `MAE` for forecast; downward/truncation bias removal for severity). |
| **M9** | **Parsimony & Complexity Honesty** | Simpler baseline (`Renewal` / `Linear-Age GLM` / `Complete Cohort`) was evaluated; `modeling_choices.csv` includes a parsimony decision; if a simpler model beats the complex model on any hindcast horizon, that trade-off is disclosed honestly in `modeling_choices.csv` or the report. |
| **M10** | **Sensitivity & Uncertainty Transparency** | Sensitivity table (`sensitivity_and_scenarios.csv` or `ifr_ihr_sensitivity.csv`) spans key assumptions with non-degenerate uncertainty intervals. |
| **M11** | **Prose-to-Artifact Traceability** | When `--report` is supplied: zero `{{...}}`/`TODO`/`TBD`, explicit limitations/caveats section present, and headline CSV values match numbers cited in prose (`SKIP [N/A]` if `--report` omitted). |
| **M12** | **Reproducibility & Zero PII Leakage** | Fixed seed present in `--scripts`, and zero forbidden PII columns (`case_name`, `contact_name`, `named_by`, `from`, `to`, `id`, `patient_name`) across all exported CSVs. |

---

## Phase 2: Manual Review & Perturbation Spot-Check

Read [`references/leakage_and_honesty_checklist.md`](references/leakage_and_honesty_checklist.md) and, for high-stakes releases, optionally run a **perturbation sanity test** (scale input cases by 0.5× or shift cut-off by −7 days and confirm fitted parameters/projections respond proportionally). Emit a signed audit summary using [`assets/audit_report_template.md`](assets/audit_report_template.md).
