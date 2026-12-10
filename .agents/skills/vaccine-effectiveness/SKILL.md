---
name: vaccine-effectiveness
description: Assess whether an outbreak vaccination campaign (or the
  intervention) is working, from whatever outbreak data are available (line
  list with test results, vaccination register or dates, contact tracing,
  serosurvey, population). Inventories the data, decides which methods the data
  support and records why, then estimates vaccine effectiveness against
  illness, infection and severe outcomes, the campaign's effect on transmission
  (Rt) and cases averted, with uncertainty, a method-selection table, a decision
  log, questions for reviewers and a plain-language summary. Use when asked to
  assess, evaluate or measure the effectiveness or impact of the intervention,
  the vaccine or the vaccination campaign, or whether it is reducing cases or
  transmission.
---

# Vaccine effectiveness and campaign impact

The question "is the intervention working?" has two parts that must be kept
apart: **does the vaccine protect the person who gets it** (vaccine
effectiveness, VE), and **has the campaign slowed the outbreak** (impact on
transmission). Outbreak data usually support the first far better than the
second. Reactive campaigns go first to places and people already exposed, so
crude comparisons are biased against the vaccine.

This skill is written for **any dataset**, not one scenario. The agent first
finds out what the data contain, then lets the data decide which methods can
run, and records the reason for every choice so that a reviewer can audit it
and a decision-maker can understand it.

## Inputs

- Required: an outbreak dataset in the project. Find it; do not assume file,
  sheet or column names. Prefer a cleaned/processed version over a raw one
  when both exist, and say which was used.
- Required for any VE estimate: vaccination status **with a date**, either per
  person or as doses by area and date.
- Optional: a data dictionary, a scenario briefing or README (read both: they
  often state expected record counts, test accuracy and the intervention
  start), answers in an existing
  `outputs/vaccine-effectiveness/questions_for_review.md` (step 1), and
  user-specified overrides (protection lag, cut-off date, pathogen, vaccine
  type).

## Tools and resources

- Python with pandas, numpy, scipy, statsmodels, matplotlib, openpyxl. Install
  missing packages with `python -m pip install --user`.
- `references/parameters.md` (in this skill folder): default parameters by
  pathogen and vaccine type, each with its source. Use it only when the data
  and briefing do not give the value.
- Scripts in `scripts/vaccine-effectiveness/`, numbered in run order, relative
  paths only, run from the project root. Put file paths, column mappings and
  parameters at the top of the first script (or in one config block) so the
  analysis can be re-pointed at new data without editing the methods.

## Instructions

### 1. Read earlier reviewer answers

If `outputs/vaccine-effectiveness/questions_for_review.md` exists and has
answers filled in, apply them, and record each in the decision log as
"Decided by reviewer". Otherwise use the defaults below.

### 2. Inventory the data and map roles

Open every data file and the data dictionary. Map what you find to these
**roles**. A role can be filled by one table, by several linked tables, or not
at all.

| Role | Minimum fields |
|---|---|
| R1 Tested line list | one row per person tested/notified; test result or classification; onset (or test) date; area |
| R2 Individual vaccination | vaccination yes/no **and date**, per person in R1 (or linkable to it) |
| R3 Aggregate doses | doses by area and date |
| R4 Population | population by area (age if available) |
| R5 Exposed cohort | contacts or other exposed people with exposure date, vaccination date and outcome |
| R6 Serosurvey | antibody result, sample date, and vaccination + exposure dates (directly or by linkage) |
| R7 Severe outcomes | admission and/or death among cases |
| R8 Case–contact pairs | infector and infectee onset dates (for the serial interval) |

Write the result to `method_selection.md` (section "Data inventory"): role,
table and columns used, how linked (key, or name matching), rows, and gaps.

Rules:
- If a column's meaning is unclear and it decides a role, ask one short
  question rather than guess.
- Linkage by name: keep only unambiguous matches (names that occur once), and
  report the share linked.
- A status field without a date ("vaccinated") is not enough for R2: it may
  include people vaccinated after illness. If dates exist anywhere, use them
  and report the share of "vaccinated" records vaccinated after onset.

### 3. Set parameters, each with a source

Resolve each parameter in this order: **user or reviewer → data dictionary /
briefing → estimate from the data → `references/parameters.md` → ask**.
Record value and source in the decision log.

- Intervention start: first date with doses > 0, unless stated.
- Cut-off: last date in the data, unless stated.
- Protection lag: from the vaccine type in `references/parameters.md`
  (default 14 days). Check it against the VE-by-time-since-vaccination curve
  (step 6); never choose the lag that gives the best VE.
- Serial interval: estimate from R8 if eligible (step 5, M8); else the
  pathogen value from `references/parameters.md`.
- Serosurvey test sensitivity and specificity: data dictionary or briefing;
  else ask. Do not invent them.
- Expected record count: from the briefing if given.

### 4. Prepare the data

1. **De-duplicate R1** before any count. Two rows are the same person when
   they share a blocking key, agree on every column where both have a value,
   and have at least 6 such columns. Apply keys in order, merging each group
   into one record (first non-blank value per column): record id; name + area;
   then area + classification plus four of age, sex, onset, report, test and
   outcome dates. Use only keys whose columns exist. If the briefing states a
   record count and the result is more than 0.1% off, or de-duplication removes
   more than 5% of rows, stop and ask.
2. **Never write names or ids to outputs.** Keep person-level data in memory
   or in `scratch/` (and say it must not be shared). Outputs carry aggregates
   only.
3. **Vaccination status at the relevant date** (onset for cases and
   test-negatives, first exposure for cohorts and serosurvey):
   *protected* ≥ lag days before; *recently vaccinated* 0 to lag−1 days
   (analyse separately, never pool); *unvaccinated* not vaccinated or
   vaccinated after the date; *unknown* status or date missing (exclude in the
   main analysis, count as unvaccinated in a sensitivity analysis). Day 0 is
   recently vaccinated.
4. **Reporting completeness:** exclude onsets in the last *d* days, *d* = 95th
   percentile of onset-to-test (or onset-to-report) delay.
5. If R1 has test-negatives and R3/R4 exist: compare the share vaccinated
   among test-negatives with register coverage for the same areas and dates.
   Close → controls represent the population and doses ≈ people is
   reasonable. Far apart → say so; TND and screening are less reliable.

### 5. Decide which methods are eligible

Check every row. For each, record in `method_selection.md`: data available
(roles), the observed count against the threshold, the decision (main / run /
sensitivity only / not run), the **reason in one sentence citing the
number**, and what it means for the result (e.g. "expected to become
estimable in about 3 weeks at current coverage"). Never drop a row silently.

| ID | Method | Needs | Eligible when | Key assumption to state |
|---|---|---|---|---|
| M1 | Test-negative design (TND) | R1 with positives and negatives, R2 | ≥ 50 protected among cases + controls after the start | Vaccination does not change the risk of the other illnesses that are tested |
| M2 | Cohort (contacts or register) | R5 | ≥ 30 protected with complete follow-up (last exposure ≥ one incubation + reporting delay before cut-off, default 14 days) | Equal exposure in vaccinated and unvaccinated |
| M3 | Screening method | cases with R2, plus R3 + R4 | ≥ 20 protected cases | Coverage is correct (doses = people unless stated) |
| M4 | Serosurvey VE against infection | R6 + known test accuracy | ≥ 20 participants protected before exposure | The assay does not detect vaccine antibodies |
| M5 | Severity given illness | R7 + R2 | ≥ 10 severe among protected cases | Conditional on illness, not overall VE against severe disease |
| M6 | Area-level impact (regression of area Rt on lagged coverage) | R1 by area + R3 + R4 | ≥ 20 complete area-weeks with coverage > 10% | Confounded by targeting |
| M7 | Early- vs late-start area comparison | R1 by area + R3 | always, if M6 not eligible | Descriptive only; confounded |
| M8 | Serial interval estimate | R8 | ≥ 30 pairs with both onsets | Pairs are true transmission pairs |

**Main estimate priority:** M1, then M2, then M3, among those eligible. State
why the higher-priority methods were not used. If no VE method is eligible,
say so plainly, report the descriptive counts, and say what data or time would
make one eligible. Do not lower thresholds to force a result; if the user
asks to, run it as "exploratory" and label it so.

Other checks to log alongside:

- **Strata (M1):** report test positivity among unvaccinated by area × week
  (range) and how many protected records fall in area-weeks with both a case
  and a control. If ≥ 50 → match on **finest area × calendar week** (fixed
  effect per stratum, keeping strata with a case, a control and a vaccinated
  record), adjusted for age group and sex (missing coded as "unknown").
  Otherwise adjust for area and week as separate terms. Never merge areas into
  larger units just because some lack vaccinated records; report the coarser
  model as a sensitivity analysis only.
- **Agreement:** if the eligible VE-against-illness methods differ by more
  than 25 percentage points, do not pick one silently: write a question for
  review. Note when methods share the same cases (M1 and M3 do) and are
  therefore not independent.

### 6. Estimate vaccine effectiveness

Run every eligible method. Report each with VE, 95% CI and the number of
records used. VE = (1 − OR or RR) × 100.

- **M1 TND.** Cases: test-positive; controls: test-negative; onset from the
  start to the completeness cut-off. Logistic regression with the strata
  above. Also: VE by time since vaccination (0–6, 7–13, 14–20, ≥ 21 days, or
  bands scaled to the lag) and by age group, and sensitivity analyses: area ×
  3-day window, coarser area × week, lag −4 and +7 days, unknown status as
  unvaccinated, crude.
- **M2 Cohort.** Attack rate in protected vs unvaccinated; risk ratio adjusted
  for age group (Poisson, robust SE). People vaccinated after exposure are a
  separate group. Exclude lost to follow-up and report how many.
- **M3 Screening.** Proportion of cases protected (PCV) against coverage in the
  same area lag days before onset (PPV): logistic model with offset
  logit(PPV) (Farrington). Count recently vaccinated cases as not protected.
  Exclude cases whose area had zero coverage at that date (they cannot be
  protected) and report how many.
- **M4 Serosurvey.** Correct seroprevalence for test accuracy (Rogan–Gladen),
  bootstrap the CI. If not eligible, report crude seropositivity by status and
  state that it cannot measure protection.
- **M5 Severity.** Odds of admission and of death in protected vs unvaccinated
  cases, adjusted for age. Label as "given illness".

**Bias check:** VE in days 0–6 should be about 0. If strongly negative it
measures targeting bias (some may be genuine: people already infected when
vaccinated). Report it; treat any bias-corrected VE as a sensitivity analysis
only, never as the main estimate.

**Lag check:** the time-since-vaccination curve should rise to its plateau
around the chosen lag. If it clearly plateaus earlier or later, write a
question for review; keep the default meanwhile.

### 7. Assess the effect on transmission

1. Serial interval: M8 if eligible, else the cited value.
2. Daily Rt city-wide from confirmed cases by onset (Cori, 7-day window), to
   the completeness cut-off. Show Rt next to protected coverage on one figure.
3. M6 if eligible, otherwise M7. State that areas were chosen because they had
   cases.
4. **Cases averted, direct only:** observed protected cases × 1/(1 − VE) −
   observed, using the main VE and its CI. Do not estimate indirect effects;
   say a transmission model would be needed (outside this skill).
5. Say plainly whether the data can or cannot show an effect on transmission
   yet, and what coverage or time would be needed to see one.

### 8. Quantify uncertainty

Write `uncertainty.md` with one row per source: what it is, how it was
handled (interval, sensitivity analysis, not handled), and how much it moves
the main estimate. Include at least: sampling error; targeting bias (days 0–6);
protection lag; area adjustment; unknown status; doses-as-people; reporting
incompleteness; area differences in testing; linkage quality; method
disagreement; methods not run. Name the source that dominates.

### 9. Write the communication files

- **`method_selection.md`, for everyone.** Data inventory (step 2) and the
  eligibility table (step 5) with reasons, plus the main-estimate choice.
- **`decision_log.md`, for modellers.** One row per check, parameter and
  assumption: date, item, observed value, rule, choice, alternative rejected,
  source (data, briefing, literature with citation, reviewer).
- **`questions_for_review.md`, for open questions.** For each stop condition,
  failed check, lag or agreement problem, or assumption that moves the main
  result by more than 10 points: what was found, why it matters, options, the
  default used now, the effect of each option, and a blank `Answer:` line.
  Carry on with the default; mark affected results "provisional".
- **`summary_for_decision_makers.md`, one page.** Lead with the answer:
  whether the vaccine protects people (VE and range in words, such as "about a
  third fewer"), whether the campaign is slowing the outbreak (yes, no, or not
  yet known), cases averted, confidence (high, medium or low, with the reason),
  **one plain sentence on which evidence was used and why**, what would change
  the conclusion, and what to watch next. No jargon without a definition, no
  unlabelled numbers.

### 10. Reply to the user

Give the answer first (two sentences), then: a table of VE by method; a short
method-selection table (method, decision, reason) including methods not run;
the transmission finding; the main uncertainty; open questions; and where the
files are. Do not present one method's estimate as settled if methods
disagree.

## Outputs

In `outputs/vaccine-effectiveness/`:

- `ve_estimates.csv`: method, outcome, comparison, VE, CI, n, main estimate
  flag, provisional flag, note
- `method_eligibility.csv`: method, roles needed, available, observed count,
  threshold, decision, reason
- `ve_by_time_since_vaccination.csv`, `ve_by_age.csv` (if M1 ran)
- `rt_city.csv`, `rt_by_area_group.csv`, `coverage_by_area.csv`,
  `cases_averted.csv`
- `figures/`: VE forest plot of all methods run; VE by time since vaccination;
  Rt with coverage; area-group comparison
- `method_selection.md`, `uncertainty.md`, `decision_log.md`,
  `questions_for_review.md`, `summary_for_decision_makers.md`

Omit a file only when its method was not run, and say so in
`method_selection.md`.

## Success criteria

1. Every role R1–R8 and every method M1–M8 appears in `method_selection.md`
   with a decision and a reason that cites an observed number.
2. Every eligible method was run, with VE, CI and n; the main estimate follows
   the priority rule; no threshold was lowered without an "exploratory" label.
3. Every parameter has a recorded source; none is taken from a previous
   dataset without one.
4. The recently vaccinated are analysed apart, and days 0–6 VE is reported as
   a bias check.
5. The reply and summary separate protection of the vaccinated from impact on
   transmission, and do not claim a transmission effect the data cannot show.
6. No output file contains names or record ids.

## Limitations and human review

- Every estimate is against *detected* illness; detection may vary by area.
- Targeted vaccination: adjustment reduces but does not remove the bias.
- Aggregate registers count doses, not people.
- Serosurvey assays may not distinguish vaccine from infection antibodies.
- Name-based linkage can miss or mismatch people.
- Thresholds in step 5 are pragmatic minimums for a usable interval, not
  guarantees of precision.
- A person must check the data inventory, the choice of main estimate, the
  parameters and their sources, the answers to `questions_for_review.md`, and
  the summary's wording before it reaches decision-makers.
