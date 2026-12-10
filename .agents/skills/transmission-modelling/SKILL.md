---
name: transmission-modelling
description: >-
  Orchestrates end-to-end outbreak transmission modelling by chaining delay distribution estimation, reporting-delay nowcasting, time-varying reproduction number (Rt) estimation, short-term trajectory projections, and forecast evaluation from surveillance data.
  Use when asked for an integrated transmission modelling pipeline covering delays, nowcasting, Rt estimation, forecasting, or evaluation from a linelist.
  Do not use when asked for only one standalone task (use delay-distribution, nowcasting, rt-estimation, or forecast-evaluation directly).
license: MIT
---

# Outbreak Transmission Modelling

## Inputs
- Required: an outbreak linelist (CSV or Excel workbook) containing symptom onset dates, reporting dates, and case classification.
- Optional: exposure or contact-pair data for incubation period or serial interval estimation, an upstream de-duplicated linelist, an explicit data cut-off date, and a forecast horizon in days.

## Tools and resources
- Language- and method-neutral across R, Python, and Julia; verify packages installed locally and ask before installing new packages.
- Delegate delay estimation to [delay-distribution](../delay-distribution/SKILL.md).
- Delegate reporting-triangle nowcasting to [nowcasting](../nowcasting/SKILL.md).
- Delegate reproduction number estimation and renewal projections to [rt-estimation](../rt-estimation/SKILL.md).
- Delegate retrospective scoring and visual forecast criticism to [forecast-evaluation](../forecast-evaluation/SKILL.md).
- If the user opts into EpiAware Julia packages, load [epiaware-packages](../epiaware-packages/SKILL.md).

## Instructions
1. **Audit data, de-duplicate, and protect privacy.** Inspect sheets, columns, and the data dictionary if present, use an upstream de-duplicated linelist when available, or remove exact and partial duplicate records while reporting counts before and after. Confirm the case definition and data cut-off date, and never write names, record identifiers, or row-level personal data to any output or chat.
2. **Stage 1: estimate delay distributions.** Follow [delay-distribution](../delay-distribution/SKILL.md) (Stages 1 to 5) to estimate onset-to-reporting delays and, when contact or exposure intervals exist, incubation period or serial interval distributions. Save handoff JSON metadata, posterior draws or covariance exports, and summaries under `outputs/transmission-modelling/delays/`, and record audit gates in `delay-analysis-log.md`.
3. **Stage 2: nowcast right-truncated counts.** Follow [nowcasting](../nowcasting/SKILL.md) (Stages 1 to 5) on the onset-to-reporting triangle constructed from the audited linelist and Stage 1 reporting delay context. Save daily nowcast quantiles, posterior draws, and plots under `outputs/transmission-modelling/nowcasting/`, and record audit gates in `nowcast-analysis-log.md`.
4. **Stage 3: estimate time-varying $R_t$ and project trajectories.** Follow [rt-estimation](../rt-estimation/SKILL.md) (Stages 1 to 5) using the Stage 1 delay handoffs and Stage 2 truncation or nowcast outputs, avoiding unadjusted backward shifting or treating incomplete recent onsets as a decline. When forward projections are requested, extend the fitted $R_t$ smoothness process over the requested horizon and convolve forward into posterior predictive case trajectories (`predicted_cases_draws.csv`). Save `rt_posterior.csv`, projection draws and quantiles, and diagnostic plots under `outputs/transmission-modelling/rt/`, and record audit gates in `rt-analysis-log.md`.
5. **Stage 4: evaluate retrospective nowcasts or forecasts.** When retrospective vintages or projections are evaluated against matured observations, follow [forecast-evaluation](../forecast-evaluation/SKILL.md) (Stages 1 to 5) to score and criticise forecasts against a simple baseline. Save evaluation outputs under `outputs/transmission-modelling/evaluation/` and record audit gates in `evaluation-analysis-log.md`.
6. **Stage 5: synthesise and hand off.** Write `outputs/transmission-modelling/summary.md` reporting headline delay parameters, nowcasted recent incidence, $R_t$ trajectories, short-term projections, and evaluation findings with 95% uncertainty intervals, right-edge caveats, links to completed checklists, and confirmation that outputs contain aggregates only.

**Stage 03 blind-commit note.** Each component skill requires a commit before revealing `assets/fixtures/reference/tier2/`. Inside a git repository or test worktree, create a real `git commit` of the blind Stage 03 script and log before reading `tier2/`. Outside git, write the blind log and record its `shasum -a 256` digest in the log before opening `tier2/`.

**Stop rules.** Stop and report to the user if required onset, reporting, or case-classification columns are missing, if fewer than 20 valid pairs or confirmed cases are available for a modelling stage, or if Stage 03 canonical fixture verification fails after diagnosis.

## Outputs
- `delay-analysis-log.md`, `nowcast-analysis-log.md`, `rt-analysis-log.md`, and (when evaluated) `evaluation-analysis-log.md` in the project root.
- `outputs/transmission-modelling/delays/` (delay handoff JSON, parameter draws, and summary tables).
- `outputs/transmission-modelling/nowcasting/` (nowcast quantiles, draws if produced, and figures).
- `outputs/transmission-modelling/rt/` (`rt_posterior.csv`, `predicted_cases_draws.csv` when projecting, figures, and summaries).
- `outputs/transmission-modelling/evaluation/` (scoring tables and plots when Stage 4 is run).
- `outputs/transmission-modelling/summary.md` (integrated synthesis, assumptions, sources, and caveats).

## Success criteria
- Fixture `SHA256SUMS` digests and Stage 03 canonical checks pass for every executed component skill.
- Recent right-edge dates are visually and textually marked as truncation-adjusted or prior-influenced rather than reported as a decline.
- `outputs/transmission-modelling/rt/rt_posterior.csv` contains finite, strictly positive, monotonically ordered quantiles aligned strictly to infection dates.
- Executed component checklists are completed honestly in their analysis logs.
- Zero personal identifiers (names or record IDs) appear in any output file.

## Limitations and human review
- Using a serial interval as a generation-interval proxy, assuming constant ascertainment, or propagating fixed delay PMFs without joint uncertainty must be flagged explicitly.
- Right-edge $R_t$, nowcasts, and forward trajectory projections remain sensitive to smoothness priors, potential behaviour or intervention shifts, and reporting-delay drift.
- A person must review the final `summary.md`, recent-trend interpretation, any literature parameter choices, and output privacy before operational release.
