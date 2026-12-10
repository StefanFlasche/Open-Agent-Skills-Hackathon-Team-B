# Modeling Integrity, Adaptability & Multi-Format Audit

> [!NOTE]
> **Status:** Completed · **Data cut-off:** 2026-04-28 · **Published to wiki:** 2026-12-10 · **Originating skill:** `modeling-audit` · **Parent hub:** [Analyses](../Analyses.md)

[[_TOC_]]

## 1. Executive Summary

Every analytical pipeline built in this project—[Real-Time Outbreak Nowcast](Outbreak-Nowcast.md) (`outbreak-nowcast`), [Outbreak Forecast](Outbreak-Forecast.md) (`outbreak-forecast`), and [Clinical Severity](Clinical-Severity.md) (`outbreak-severity`)—was independently audited by the separate `modeling-audit` meta-skill across **12 scientific integrity gates (`M1–M12`)**, stress-tested across **6 distinct file/container formats**, and verified across **5 data-availability & task-scope regimes** to confirm:

1. **Zero temporal data leakage** in out-of-sample hindcasts & retrospective nowcast evaluations (`date_reporting <= T_eval`, neutral optimizer initialization, cutoff-sliced vaccination supply, alerts/baselines, and VE priors).
2. **Zero hardcoded scenario answers** (all regions, index ward, referral facility, age bands, cut-off dates, and natural history parameters are inferred dynamically from input data).
3. **Parsimony first & persistent assumptions logging**: 4-tier modular ladder (`Tier 0` → `Tier 1A` → `Tier 1B` → `Tier 2`) with explicit `data_capabilities.csv`, `modeling_choices.csv`, and **37 explicit modeling assumptions** consolidated in [Modeling Assumptions Register](Modeling-Assumptions-Register.md).
4. **Dual Rt triangulation & honest probabilistic calibration**: both **Cori (2013)** and **EpiNow2 GP-Renewal** cross-checked alongside mechanistic SEIRV NGM (`1.36` vs `1.24` vs `1.36` in forecast; `1.39` & `1.38` on nowcast vs `0.63` false crash on raw onset), beating all naive baselines on `WIS`, `CRPS`, and `MAE`.
5. **100% format-agnostic ingestion** with exact numerical parity across Excel, CSV, TSV, JSON, RDS, Stata `.dta`, gzipped CSV, SQLite, and ZIP archives (plus clean Parquet reader detection).

### Latest 12-Gate Audit Scorecards
- **`outbreak-nowcast`** (`nowcast_realtime/`): **12 PASS / 0 SKIP / 0 FAIL** — [nowcast audit CSV](../.attachments/outbreak-nowcast/modeling_audit_summary.csv), [nowcast benchmarks CSV](../.attachments/outbreak-nowcast/nowcast_benchmarks.csv)
- **`outbreak-forecast`** (`forecast_4weeks/`): **12 PASS / 0 SKIP / 0 FAIL** — [forecast audit CSV](../.attachments/outbreak-forecast/modeling_audit_summary.csv), [forecast benchmarks CSV](../.attachments/outbreak-forecast/forecast_benchmarks.csv)
- **`outbreak-severity`** (`severity_estimates/`): **11 PASS / 1 SKIP [N/A] / 0 FAIL** — [severity audit CSV](../.attachments/clinical-severity/modeling_audit_summary.csv), [severity benchmarks CSV](../.attachments/clinical-severity/severity_benchmarks.csv)

---

## 2. Two-Layer Analytical, Audit & Publishing Architecture

::: mermaid
flowchart LR
  D["Any Format Input<br/>(CSV/TSV/Parquet/JSON/SQLite/Excel/ZIP)"] --> L["load_surveillance_data.R<br/>(Synonym + Column-Signature Discovery)"]
  L --> N["outbreak-nowcast<br/>(NB-GAM + Chain-Ladder + Dual Rt)"]
  L --> F["outbreak-forecast<br/>(Tier 0 / 1A / 1B / 2 + Dual Rt)"]
  L --> S["outbreak-severity<br/>(Minimal -> Full Suite)"]
  N --> A["modeling-audit meta-skill<br/>(12 Integrity Gates M1-M12)"]
  F --> A
  S --> A
  A --> W["wiki-publisher skill<br/>(12 Wiki Gates W1-W12)"]
  W --> K["Living Wiki<br/>(Documentation/ + .attachments/)"]
:::

See full skill inventory in [Available Skills](../Skill/Available-Skills.md).

---

## 3. Data- & Task-Driven 4-Tier Parsimony Verification (5 Regimes)

Both analytical skills profile input dimensions into `data_capabilities.csv` and select the simplest justified model tier based on **what data exists** and **what work is requested** (`--scope aggregate|spatial|clinical|policy|auto`):

| Regime Tested | Auto-Selected Tier | Skill Checker (`12` gates) | `modeling-audit` (`M1–M12`) | Key Out-of-Sample / Calibration Metrics |
|---|---|---|---|---|
| **1. Single region, no age/mob/vacc** | Tier 0 (`Renewal + Cori Rt`, 2.1s) | 9 PASS / 3 SKIP [N/A] / **0 FAIL** | 11 PASS / 1 SKIP / **0 FAIL** | 14d WIS = 119.2 (relWIS 0.17 vs Persist, 0.35 vs LogLin), MAPE = 5.0%, 95% PI = 100% |
| **2. 5 regions, NO age/mob/vacc** | Tier 1A (`5×1 Spatial-Only SEIR`, 14.2s) | 10 PASS / 2 SKIP [N/A] / **0 FAIL** | 11 PASS / 1 SKIP / **0 FAIL** | 14d WIS = 39.8 (relWIS 0.06/0.11), MAPE = 5.8%, Spatial MAE skill = +4.1% |
| **3. 1 region, 3 custom ages (`0-17/18-64/65+`)** | Tier 1B (`1×3 Dynamic-Age SEIR`, 17.1s) | 9 PASS / 3 SKIP [N/A] / **0 FAIL** | 11 PASS / 1 SKIP / **0 FAIL** | 14d WIS = 57.9 (relWIS 0.08/0.16), MAPE = 10.1%, 95% PI = 100% |
| **4. Full 30×4 data with `--scope aggregate`** | Tier 0 (`Renewal + Cori Rt`, 2.5s) | 9 PASS / 3 SKIP [N/A] / **0 FAIL** | 11 PASS / 1 SKIP / **0 FAIL** | Refused to over-engineer; 14d WIS = 119.2, MAPE = 5.0% |
| **5A. Full 30×4 zero-leakage forecast** | Tier 2 (`30×4 Modular SEIRV`) | **12 PASS / 0 FAIL** | **12 PASS / 0 FAIL** | 14d WIS = 32.2 (relWIS 0.05/0.09/0.13), MAPE = 4.4%, Ward Spearman = 0.956, Spatial skill = +51.2% |
| **5B. Bare 4-col vs Full clinical severity** | Minimal CFR-Only (3.4s) & Full Suite (8.4s) | **0 FAIL** (10+2 & 12/12) | **0 FAIL** (10+2 & 11+1) | CFR 3.20% / 3.19%, AJ-IPW gap 0.24–0.25 pp, U-shaped GAM dAIC = −174.0 (CHR) / −10.6 (CFR) |

---

## 4. Zero-Leakage Hindcast Remediation

During the `modeling-audit` static code review of `run_forecast.R`, four subtle temporal leakage pathways were identified and eliminated:

| Leakage Vector Found | Remediation Applied |
|---|---|
| Hindcast `optim()` warm-started from full-data `par_map` | Replaced with neutral `par_init` inside `run_hindcast()` |
| Full-horizon `v_eff_base` passed future vaccination doses past `T_hc` | Built strictly cutoff-sliced `v_daily_hc` from `vacc[date <= cutoff_date]`, projecting `(T_hc+1):Tn` from pre-cutoff 7-day supply |
| Alert investigation rates `inv_rate_w` and baselines `base_w` spanned full period | Recomputed `inv_hc` and `base_hc` strictly from `alerts[date <= cutoff_date]` |
| Causal TND VE prior used cases reported after `cutoff_date` | Re-estimated `ve_mu_hc` strictly from `co[date_reporting <= cutoff_date]` (with neutral weak prior fallback when `< 20` vaccinated cases) |

Even with **100% zero leakage**, 14-day hindcast MAPE improved from **4.8% → 4.4%** and 30-ward spatial MAE skill rose from **50.1% → 51.2%**.

---

## 5. Multi-Format Data Ingestion Parity

Verified identical deduplicated counts (`51,672 / 52,957`, `1,285` merged) and exact severity estimates (`CFR = 3.19%`, `CHR = 15.48%`, `HFR = 16.84%`, `IFR = 1.25%`) across:

- **Excel workbook** (`.xlsx`)
- **Mixed-format directory with renamed files** (`.csv`, `.tsv`, `.json`, `.rds`, Stata `.dta`, `.csv.gz`)
- **SQLite database with renamed tables** (`tbl_cases`, `tbl_signals`, `tbl_pairs`, etc., via zero-dependency Python `sqlite3` bridge)
- **ZIP archive** containing mixed CSV/TSV/JSON files
- **Explicit per-table CLI overrides** (`--linelist *.csv --alerts *.sqlite::tbl_signals --population *.dta`)
- **Parquet / Feather detection**: tries R `arrow` → R/CLI `duckdb` → Python `pyarrow`/`polars`/`pandas`/`duckdb` bridge and emits a clear actionable error if none are installed.

---

## 6. Attached Audit Scorecards & Benchmark Artifacts

- Forecast 12-Gate Audit: [outbreak-forecast/modeling_audit_summary.csv](../.attachments/outbreak-forecast/modeling_audit_summary.csv)
- Forecast Naive Baselines & WIS/CRPS: [outbreak-forecast/forecast_benchmarks.csv](../.attachments/outbreak-forecast/forecast_benchmarks.csv)
- Forecast Modeling Choices: [outbreak-forecast/modeling_choices.csv](../.attachments/outbreak-forecast/modeling_choices.csv)
- Severity 12-Gate Audit: [clinical-severity/modeling_audit_summary.csv](../.attachments/clinical-severity/modeling_audit_summary.csv)
- Severity Calibrated-vs-Naive Benchmarks: [clinical-severity/severity_benchmarks.csv](../.attachments/clinical-severity/severity_benchmarks.csv)
- Severity Modeling Choices: [clinical-severity/modeling_choices.csv](../.attachments/clinical-severity/modeling_choices.csv)
