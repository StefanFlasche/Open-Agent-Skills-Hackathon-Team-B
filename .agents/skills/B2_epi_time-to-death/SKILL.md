---
name: B2_epi_time-to-death
description: >-
  Estimates the time from symptom onset to death among confirmed deaths,
  with a right-truncated gamma mean and 95% interval. Writes a CSV. Use
  when asked for onset to death or time to death. The case fatality ratio
  itself belongs to B2_epi_cfr_skill.
---

# Time from onset to death

Estimate how long after symptom onset a confirmed death occurs. Do not
convert this distribution into a case fatality ratio; `B2_epi_cfr_skill` does that
and already writes `outputs/case-fatality/delay_parameters.csv`.

## Inputs

- De-duplicated line list: if `outputs/descriptive-epi/B2_epi_confirmed-count/linelist_deduplicated.xlsx`
  exists, read its `linelist` sheet instead of the processed workbook's `linelist` sheet.
  It is the same line list with duplicate records of the same person removed and names
  dropped (`B2_epi_confirmed-count`). Say which one was used. Other sheets still come from
  the processed workbook.
- If `outputs/case-fatality/delay_parameters.csv` exists and has a row with
  `parameter` onset_to_death and `stratum` Overall, reuse that row. Say
  that it was reused. Do not fit a second, competing distribution.
- Otherwise use processed `linelist`: `case_type`, `outcome`, `date_onset`,
  `date_outcome`. Last day 28 April 2026.

## Tools and resources

- R, `readxl`, `fitdistrplus`, `stats::optim`. This is the same
  right-truncated gamma used by `B2_epi_cfr_skill`.

## Instructions

1. Keep confirmed deaths with onset and death dates, death on or after
   onset, and both dates on or before 28 April 2026.
2. If fewer than 20 such deaths exist, do not fit a distribution. Search
   for human avian influenza A(H5N1) onset-to-death, cite the source, and
   label it as literature.
3. Otherwise report n, observed median, and observed mean. Fit a gamma
   (`shape` and `scale`, mean = shape × scale) with `fitdist` on the
   observed delays, then a right-truncated likelihood with `optim`:
   log f(delay) minus log F(last day − onset). Same-day delays stay in
   the observed mean. In the continuous likelihood enter them as half a
   day, or half the remaining time if less than half a day remains.
4. Use the truncated fit if it converges and the mean is between 1 and 60
   days. Otherwise use the observed fit and say the truncation correction
   failed. Give a 95% interval for the mean from the Hessian.
5. Do not describe the reporting delay as time to death.

## Outputs

- `outputs/descriptive-epi/time-to-death/time_to_death.csv` with columns
  `n`, `observed_median`, `observed_mean`, `gamma_shape`, `gamma_scale`,
  `gamma_mean`, `mean_low`, `mean_high`, `source`, `notes`.
- A short `time_to_death.md` next to it.

## Success criteria

- The file has one overall row. The mean equals shape times scale.
- The source is `data` or a full citation, not an unsourced number.
- The case fatality ratio is not reported as the result of this skill.

## Limitations and human review

- The interval is for the mean delay, not for the case fatality ratio.
- Right truncation matters while deaths are still occurring. A person
  should check that the truncated mean is not shorter than the observed mean
  without an explanation.
