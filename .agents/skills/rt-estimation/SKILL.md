---
name: rt-estimation
description: Estimates the reproduction number (R0, time-varying Rt, case
  reproduction number) of an outbreak from case data, with the delay
  distributions it needs (generation/serial interval, incubation period,
  reporting delay) and full uncertainty. Chooses between renewal-equation
  (Cori/EpiEstim, EpiNow2), Wallinga-Teunis, exponential growth rate,
  branching-process/contact-tracing, compartmental-model and final-size or
  serology methods according to the data and their assumptions, and
  cross-checks with a second method. Language-agnostic method specification,
  reference implementation in R (core also in Python). Use when asked for Rt, R0, R, reproduction
  number, transmissibility, "is the epidemic growing", "is the intervention
  working", growth rate or doubling time.
---

# Rt estimation

Estimate how many secondary cases each case causes, how that changes over
time, and how sure we are. The method rules in `references/` are written as
formulas and pseudocode so they can be implemented in any language. **R is the
default** and a tested implementation is bundled in `scripts/`; its core
methods are also bundled in Python (standard library only).

## Inputs
- Required: case data with dates. Either a **line list** (one row per case,
  ideally onset date and report date) or **daily incidence** (date, cases).
- Required for most methods: a **generation interval (GI)**. Estimate it from
  linked case pairs (serial interval) if available, else take mean and SD
  from the literature with their uncertainty. Never invent one silently.
- Optional, strongly recommended:
  - report dates, to fit the reporting delay and nowcast recent cases
  - exposure windows (contact tracing), for the incubation period
  - case status (confirmed, suspected, not a case) and test positivity
  - imported versus locally acquired cases
  - transmission pairs or clusters (offspring distribution), serology,
    population size, vaccination coverage
- The extract date: the last date the data are complete up to.


## Tools and resources
- `references/methods.md`: catalogue of Rt methods with assumptions, data
  needs, when to use and **when not to use**, uncertainty, R and Python
  packages, and how the bundled methods performed in validation. Read it
  before choosing.
- `references/delays.md`: how to estimate GI, serial interval (including
  negative values), incubation and reporting delays with censoring and right
  truncation, and how to nowcast.
- `references/uncertainty.md`: every source of uncertainty and how to
  propagate it, ascertainment checks, what intervals to report.
- `references/porting.md`: language-neutral pseudocode of the bundled
  algorithms and the status of the Python port.
- `scripts/` (R; needs only base R, MASS optional):
  - `fit_delay.R`: fits lognormal, gamma and Weibull delays (or a normal
    serial interval with `--allow-negative yes`) with daily censoring,
    exposure windows and truncation; compares them by AIC; prints a
    truncation-adjusted mean delay per week to detect trends
  - `estimate_rt.R`: Cori renewal, Wallinga-Teunis, growth rate, growth rate
    by report date (nowcast check) and renewal on back-calculated infections
    (Rt by infection date); nowcasting, weighted and imported cases,
    overdispersion, simulation-based uncertainty, reliability flags
  - `check_ascertainment.R`: weekly tests, positivity, alerts investigated
    and validated, untested suspected cases; flags changes that could mimic
    a change in transmission
  - `validate.R`: simulates outbreaks with a known Rt in six scenarios
    (baseline, reporting delay change, drop in detection, imported cases,
    small outbreak, long incubation) and checks coverage, bias and that the
    expected warnings fire. Run after changing any script.
  - `tests/run_tests.R`: edge-case tests (single case, sparse data, bad
    dates, missing columns, bad options, Python port). Run after changing
    any script; all must pass.
  - `rt_lib.R`: the functions the scripts share
  - `python/rt_estimate.py`: standard-library Python port of `fit_delay` and
    the Cori, Wallinga-Teunis and growth methods; same CSV outputs
- If R packages `EpiEstim`, `EpiNow2`, `epidist` or `primarycensored` are
  installed and the user prefers them, use them; the bundled scripts are a
  dependency-free fallback.

## Instructions
1. **Language.** Use R unless the user asks for another language or the
   project clearly uses one. For Python use `scripts/python/rt_estimate.py`
   (core methods; see the parity table in `references/porting.md`). In
   another language, implement from `references/porting.md`. Keep the same
   steps, checks and outputs.
2. **Understand the data.** Find the date fields, the extract date, case
   classification, duplicates and missing dates. Remove duplicates and report
   how many. Decide which cases count (confirmed; suspected weighted by test
   positivity; not "not a case"). Separate imported cases if recorded.
   **Weighting untested suspected cases:** give each the test positivity
   among tested alerts with a similar date, matched on the same date the
   series uses (onset date for an onset series), pooled over ±3 days, and by
   area or age group if positivity differs between them and there are 30
   or more tested per stratum. Do not use one overall positivity when it
   changes over time. Report the values used.
3. **Check ascertainment** with `check_ascertainment.R` (tested people,
   alerts, untested suspects). Report its flags. Rising positivity with flat
   testing can be real growth against a stable background of other illness,
   or a testing ceiling: say which the data support.
4. **Estimate the delays** (`references/delays.md`):
   - serial interval from transmission pairs. If negative intervals occur,
     fit with `--allow-negative yes` and derive the GI with `--gi-from-si yes`
     (needs the incubation period); otherwise the serial interval is used
     as the GI. Use pairs where both are cases by the same definition used
     for incidence.
   - incubation period from exposure windows (also used for Rt by infection
     date).
   - onset-to-report delay from **every record that enters the case series**
     (including weighted suspected cases): truncation acts on the report
     date, so leaving out recently reported records biases the delay short.
   Report mean, SD, median and 95th percentile with 95% intervals, and the
   weekly trend `fit_delay.R` prints.
5. **Choose the methods** with the decision table in `references/methods.md`.
   Default for an ongoing outbreak with daily case counts (what
   `estimate_rt.R` runs when the inputs allow):
   - primary: renewal equation (Cori) by onset date, with nowcasting and
     overdispersion
   - Rt by infection date (renewal on back-calculated infections) when the
     incubation period is known: report it, as this is the date
     decision-makers usually assume
   - Wallinga-Teunis when looking back at cohorts or interventions
   - cross-checks: growth rate of nowcast onsets, and growth rate by report
     date (does not depend on the nowcast). They are only valid where Rt was
     stable over their window and imported cases are under 10% of it; the
     script flags this. In validation their
     intervals covered the truth less often in harder scenarios (down to 72%), so never report
     them as the primary estimate.
   - Do not use a method whose assumptions are violated; say which you
     rejected and why.
6. **Run** with uncertainty in every input that has it (GI parameters,
   reporting-delay parameters, nowcast, weighted cases, overdispersion). R:
   ```
   Rscript scripts/fit_delay.R --input pairs.csv --primary onset_infector \
     --secondary onset_infectee --truncation-date <extract> --out si_fit.csv
   Rscript scripts/fit_delay.R --input exposures.csv --primary-lower start \
     --primary-upper end --secondary onset --truncation-date <extract> \
     --out inc_fit.csv
   Rscript scripts/estimate_rt.R --input cases.csv --date-col date_onset \
     --report-col date_reporting [--weight-col w] [--imported-col imported] \
     --gi-fit si_fit.csv --incubation-fit inc_fit.csv --out-dir <run>/rt
   Rscript scripts/check_ascertainment.R --tests tested.csv \
     --date-col date_onset --result-col result [--alerts alerts.csv] \
     [--pending suspects.csv] --out-dir <run>/ascertainment
   ```
   Run the scripts from any folder; write outputs to the user's analysis or
   run folder, never into the skill folder.
   Sensitivity runs: `--gi-dist gamma` (or `--rep-dist`) uses another family
   from the same fit file; `--window 14`; `--rep-days 14` when the
   reporting delay changed; `--filter "area=X"` for one area;
   `--overdispersion none` only to show its effect.
   If the preferred method (for example EpiNow2) is not installed, say so,
   use the bundled methods, and do not install packages without asking.
7. **Check** (see success criteria): agreement between methods; the nowcast
   check (Cori against report-date growth); the reporting-delay stability
   warning; enough cases per window; sensitivity to the GI and the
   reporting-delay family. If two distributions give different answers,
   report both.
8. **Stop and tell the user** instead of reporting a number when:
   - fewer than about 12 cases fall in every window, or the outbreak has
     fewer than about 30 cases in total: give a range from the growth rate or
     from secondary cases in contact tracing, clearly marked as rough
   - no GI is available from the data or a credible source
   - case ascertainment or the case definition changed sharply during the
     period, so changes in counts are not changes in transmission
   - most recent cases have not been reported yet (completeness under 50%
     for the whole last GI): give the latest reliable estimate and its date
     instead

## Outputs
Save in the user's output folder:
- `*_fit.csv` (+ `*_by_week.csv`): each fitted delay, all candidate
  distributions with AIC, and the weekly trend
- `rt/rt_estimates.csv`: date, method, median, 50% and 95% intervals,
  P(R > 1), completeness, reliable flag, date type (onset or infection),
  checks (curvature, R stable over the growth window)
- `rt/incidence.csv`: observed and nowcast cases per day, overdispersion
- `rt/rt_plot.png`, `rt/summary.txt`
- `ascertainment/`: weekly table, flags, plot
- a short written summary containing:
  - the **latest reliable Rt** with 95% interval, its date, whether the date
    is onset or infection, and P(R > 1)
  - the trajectory (rising, stable, falling; when it changed)
  - the delays used, with their source and any trend
  - methods used and methods rejected, with the reason; agreement between
    methods and the result of the nowcast check
  - ascertainment flags
  - assumptions and limitations (`references/uncertainty.md`)

## Success criteria
- Every Rt has a 95% interval that includes GI, nowcast and overdispersion
  uncertainty, not only Poisson noise.
- The latest estimate called reliable has at least 80% of its cases already
  reported on every day of its window (90% for infection-date estimates), at
  least 12 observed cases in the window, and the cut-off is stated.
- At least two independent methods were run when their assumptions hold, and
  their agreement or disagreement is reported.
- Delays were fitted with censoring and truncation, and their source,
  uncertainty and trend are given.
- Ascertainment was checked and its flags are reported.
- A reader can rerun the analysis from the saved code, inputs and options.

## Limitations and human review
- Rt measures transmission among detected cases; a change in testing,
  case definition or reporting changes Rt estimates without a change in
  transmission. A person should review the ascertainment flags.
- The GI derived from the serial interval assumes incubation periods are
  independent of each other and of infectiousness; the script warns when
  this is implausible.
- Nowcasts assume the reporting delay stays as fitted. If the system is
  overwhelmed, the nowcast and recent Rt are too high; the report-date
  growth check helps to spot this.
- Back-calculated infections are unreliable for the last incubation period;
  those estimates are flagged.
- In validation (`scripts/validate.R`, six scenarios) the renewal and
  Wallinga-Teunis 95% intervals covered the realised Rt 88–100% of the time
  except when detection changed mid-outbreak (76–86%, flagged by the
  ascertainment check); growth-rate intervals 72–100%. Details in
  `references/methods.md`.
- Rt for a whole country can hide areas with very different transmission;
  stratify by area if numbers allow (`--filter`).
- An epidemiologist should check the GI source, the case selection, and the
  wording of the conclusion before it is shared.
