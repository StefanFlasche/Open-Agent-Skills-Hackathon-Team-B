---
name: B2_epi_incubation-period
description: >-
  Estimates the incubation period from exposure contact dates to symptom
  onset, using an interval-censored method when both contact bounds exist.
  Writes a CSV. Use for incubation period or time from exposure to symptoms.
---

# Incubation period

Estimate the time from exposure to symptom onset for cases that have a
recorded contact with a source case.

## Inputs

- De-duplicated line list: if `outputs/descriptive-epi/B2_epi_confirmed-count/linelist_deduplicated.xlsx`
  exists, read its `linelist` sheet instead of the processed workbook's `linelist` sheet.
  It is the same line list with duplicate records of the same person removed and names
  dropped (`B2_epi_confirmed-count`). Say which one was used. Other sheets still come from
  the processed workbook.
- Processed `linelist`: `case_type`, `date_onset`, `date_first_contact`,
  `date_last_contact`. Confirmed cases are the primary set. Suspected
  cases are a separate row if any have both an onset and a contact date.
- Last day: 28 April 2026. Do not copy names.

## Tools and resources

- `coarseDataTools::dic.fit` for a doubly interval-censored lognormal or
  gamma incubation period (Reich and colleagues, Statistics in Medicine,
  2009). Use it when there are at least 20 confirmed cases with an
  exposure window and an onset date. Otherwise describe the observed
  differences and do not force a fit.

## Instructions

1. Exposure window: lower bound `date_first_contact`, upper bound
   `date_last_contact`. If only one contact date is present, set both
   bounds to that date and say the exposure is a single day, not a window.
2. Onset is treated as a single day (`date_onset` to `date_onset`) unless
   it is missing, in which case the row is excluded and counted.
3. Drop rows where onset is before the start of exposure. Count them.
4. With at least 20 usable confirmed rows, fit with `dic.fit`. Record the
   distribution, median, and 95% interval if the function returns them.
   If the fit fails, report the failure and the observed median of
   onset minus last contact. Do not invent parameters.
5. This is not the serial interval and not the time from onset to death.

## Outputs

- `outputs/descriptive-epi/incubation-period/incubation.csv`: `group`
  (`confirmed` or `suspected`), `n_window`, `n_single_day`, `n_excluded`,
  `observed_median_days`, `fitted`, `median_days`, `low`, `high`, `notes`.
- `incubation.md` with the definition and whether `dic.fit` was used.

## Success criteria

- Exclusions are counted.
- A fitted median is present only when at least 20 confirmed rows were used
  and the fit succeeded.
- No names are in the files.

## Limitations and human review

- Contact dates exist for only a minority of cases, so this is the
  incubation period among cases with a recorded source, not among all cases.
- A person should check that single-day exposures were not described as
  interval-censored.
