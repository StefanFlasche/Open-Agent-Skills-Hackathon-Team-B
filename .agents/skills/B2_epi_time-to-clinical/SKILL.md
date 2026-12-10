---
name: B2_epi_time-to-clinical
description: >-
  Estimates the delay from symptom onset to hospital admission as time to
  clinical presentation. Writes a CSV. Use for time to clinical
  presentation, onset to admission, or care-seeking delay.
---

# Time to clinical presentation

The line list has no date of first clinical presentation apart from
hospital admission. Use onset to admission for admitted cases, and state
that people who were never admitted are excluded.

## Inputs

- De-duplicated line list: if `outputs/descriptive-epi/B2_epi_confirmed-count/linelist_deduplicated.xlsx`
  exists, read its `linelist` sheet instead of the processed workbook's `linelist` sheet.
  It is the same line list with duplicate records of the same person removed and names
  dropped (`B2_epi_confirmed-count`). Say which one was used. Other sheets still come from
  the processed workbook.
- Processed `linelist`: `case_type`, `date_onset`, `date_admission`,
  `hospital`, `health_zone`. Last day 28 April 2026.

## Tools and resources

- R, `readxl`, `fitdistrplus` for a descriptive gamma of the observed
  positive delays. Do not apply the death-delay truncation here; admission
  is observed for the people who were admitted.

## Instructions

1. Primary set: confirmed cases with both onset and admission, admission
   on or after onset, and admission on or before 28 April 2026.
2. Report n, median, mean, and the share of all confirmed cases who have
   an admission date. The complement were not known to be admitted.
3. Fit a gamma (`shape`, `scale`) with `fitdist` if n is at least 20.
   Report the mean. If the fit fails, report the observed median only.
4. Count admission before onset and leave those rows out of the fit.
5. Give the same median by health zone. Do not call this a hospital
   fatality ratio.

## Outputs

- `outputs/descriptive-epi/time-to-clinical/time_to_clinical.csv`:
  `stratum`, `n`, `median_days`, `mean_days`, `gamma_shape`,
  `gamma_scale`, `admitted_confirmed`, `confirmed_cases`.
- `time_to_clinical.md` stating that admission is the proxy.

## Success criteria

- The overall median is computed only from non-negative delays.
- The share admitted is admitted confirmed divided by all confirmed.
- No case fatality ratio is presented as this result.

## Limitations and human review

- Cases who presented to care but were not admitted are invisible.
- A person should not read a short delay as evidence that care was timely
  for people who stayed in the community.
