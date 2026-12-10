---
name: outbreak-nowcast
description: >-
  Generate real-time delay-corrected outbreak nowcasts (correcting right-truncation,
  reporting delays, pending lab tests, and MCAR date blanking) and real-time Rt
  estimates (both Cori 2013 and EpiNow2 GP-Renewal) from surveillance data in any
  tabular or container format (CSV, TSV, Parquet, Feather, JSON, Excel, SQLite,
  DuckDB, RDS, Stata/SPSS, ZIP, or mixed-format folders). Combines a Penalized
  Negative Binomial GAM (mgcv REML; NobBS/epinowcast-style) with an independent
  Empirical Mack Chain-Ladder (baselinenowcast-style), optional un-truncated alerts
  cross-check, strictly zero-leakage retrospective validation against 3 naive
  baselines, and a persistent Modeling Assumptions Register. Use when asked to
  nowcast recent incidence, correct reporting delays / right-truncation, or prevent
  the reporting-delay decline fallacy in real-time outbreak tracking.
---

# Real-Time Outbreak Nowcast (`outbreak-nowcast`)

Resolve right-truncation and reporting delays in real-time epidemic surveillance so decision-makers never mistake incomplete recent onset counts for an epidemic decline.

## Inputs
- **Format-agnostic surveillance data** (`--input <file_or_dir>`, or explicit `--linelist`, `--alerts`, `--contacts`):
  - Accepts `.csv`, `.csv.gz`, `.tsv`, `.parquet`, `.feather`, `.json`, `.ndjson`, `.xlsx`/`.xls`, `.sqlite`/`.db`, `.duckdb`, `.rds`/`.rdata`, `.dta`/`.sav`, `.zip`, or mixed-format directories via `scripts/load_surveillance_data.R`.
  - **Required role**: `linelist` containing `date_onset` and `date_reporting` (optional: `case_type`, `health_zone`/`ward`, `id`/`case_name`).
  - **Optional roles**: `alerts` (un-truncated external trend cross-check), `contacts` (empirical serial interval for real-time $R_t$).
- **Optional CLI flags**:
  - `--output-dir`: Output directory (default: `outputs/nowcast`).
  - `--cutoff`: Data cut-off date `YYYY-MM-DD` (default: latest `date_reporting`).
  - `--max-delay`: Maximum reporting delay $D_{\max}$ in days (default: `auto` = 99th percentile clamped to `[10, 21]`).
  - `--rt-methods`: `both` (default: Cori + EpiNow2), `cori`, or `epinow2`.
  - `--epinow2-backend`: `auto` (native `EpiNow2::epinow` if installed, else faithful R Matérn-3/2 GP-Renewal Laplace), `native`, or `laplace`.
  - `--seed`: Random seed (default: `20260429`).

## Tools & Bundled Scripts
- `.agents/skills/outbreak-nowcast/scripts/load_surveillance_data.R` — format-agnostic multi-format ingestion.
- `.agents/skills/outbreak-nowcast/scripts/estimate_rt_methods.R` — dual Cori (2013) + EpiNow2 GP-Renewal $R_t$ helper.
- `.agents/skills/outbreak-nowcast/scripts/run_nowcast.R` — end-to-end NB-GAM + Mack Chain-Ladder + zero-leakage retrospective validation + Assumptions Register pipeline.
- `.agents/skills/outbreak-nowcast/scripts/check_nowcast.R` — automated 12-criterion verification gate (`N1–N12`).
- `.agents/skills/outbreak-nowcast/references/implementation_blueprint.md` — exact reporting-triangle, pending-test, blanking, and validation equations.
- `.agents/skills/outbreak-nowcast/assets/report_template.md` — structured executive report template.

## Instructions

1. **Run the nowcasting pipeline**:
   ```bash
   Rscript .agents/skills/outbreak-nowcast/scripts/run_nowcast.R \
     --input <file_or_directory_any_format> \
     --output-dir <output_dir>
   ```
2. **Inspect outputs & write report**:
   - Review `outputs/daily_nowcast.csv`, `outputs/reporting_delay_distribution.csv`, `outputs/nowcast_benchmarks.csv`, `outputs/rt_comparison.csv`, `outputs/modeling_assumptions.csv`, and `modeling_assumptions.md`.
   - Write `<output_dir>/nowcast_report_<cutoff>.md` using `assets/report_template.md`, copying numbers exclusively from the CSVs.
3. **Run the 12-criterion verification gate (`N1–N12`)**:
   ```bash
   Rscript .agents/skills/outbreak-nowcast/scripts/check_nowcast.R \
     --input <file_or_directory_any_format> \
     --output-dir <output_dir> \
     --report <output_dir>/nowcast_report_<cutoff>.md
   ```
4. **Optional integrity audit & wiki publication**:
   - Certify via `modeling-audit` (`node .agents/skills/modeling-audit/scripts/audit_modeling.mjs --output-dir <output_dir> --scripts .agents/skills/outbreak-nowcast/scripts/run_nowcast.R,.agents/skills/outbreak-nowcast/scripts/estimate_rt_methods.R --report <output_dir>/nowcast_report_<cutoff>.md --task nowcast`).
   - Publish & register in the wiki via `wiki-publisher` (`--mode analysis --page Outbreak-Nowcast` followed by `--mode register` and `check_wiki.mjs`).

## Outputs
Saved under `<output_dir>/`:
- `outputs/`: `daily_nowcast.csv`, `reporting_delay_distribution.csv`, `nowcast_benchmarks.csv`, `rt_comparison.csv`, `sensitivity_and_scenarios.csv`, `data_capabilities.csv`, `modeling_choices.csv`, `modeling_assumptions.csv`, `run_metadata.csv` (plus `regional_nowcast.csv` when `n_regions > 1`).
- `figures/` (300 DPI PNG): `fig1_nowcast_epi_curve_and_rt.png`, `fig2_reporting_delay_triangle_and_drift.png`, `fig3_retrospective_validation_and_zones.png`.
- `nowcast_report_<cutoff>.md`, `modeling_assumptions.md`, and `verification_summary.csv`.

## Success Criteria (12 Pass/Fail Gates: `N1–N12`)
1. **N1**: All required CSVs, `modeling_assumptions.md`, and 3 PNGs present and non-empty.
2. **N2**: Zero PII column or token leakage across all CSVs, `modeling_assumptions.md`, and report.
3. **N3**: Reporting delay PMF sums to 1, CDF is monotonic to 1, and recent-vs-all drift is audited.
4. **N4**: Nowcast dominates raw onset counts over the incomplete window with finite ordered 50%/95% PIs.
5. **N5**: NB-GAM Primary and Empirical Mack Chain-Ladder 7d totals agree within `<= 25%` (and align with un-truncated alerts when present).
6. **N6**: Zero-leakage retrospective validation (`date_reporting <= T_eval`) yields finite WIS, CRPS, MAE, and `95% PI coverage >= 70%`.
7. **N7**: Calibration honesty (anti-gaming: `cov95 >= 70%`, `cov95 >= cov50`, `sharpness_rel95` in `0.05..2.5`).
8. **N8**: Primary NB-GAM strictly beats Naive Raw Onset (`rel_wis < 0.50`) and Naive Flat Persistence on WIS and MAE.
9. **N9**: Dual real-time $R_t$ (EpiNow2 + Cori) finite and positive on nowcasted curve, contrasted against downward-biased naive raw-onset Cori.
10. **N10**: Sensitivity grid covers `>= 3` delay-tail / pending-test scenarios.
11. **N11**: Visual artifacts `> 40 KB` and report free of placeholders with explicit reporting-delay explanation.
12. **N12**: Regional nowcast disaggregation present when `n_regions > 1` (`SKIP [N/A]` for single-region input).
