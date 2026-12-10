---
name: B2_epi_lab-positivity
description: >-
  Estimates laboratory positivity as confirmed tests divided by all tests,
  overall and by week, ward, and health zone. Writes a CSV. Use for
  positivity rate, percent positive, or test results.
---

# Laboratory positivity

Positivity is the share of tested alerts that are confirmed. It is not the
share of all alerts, and it is not an attack rate.

## Inputs

- De-duplicated line list: if `outputs/descriptive-epi/B2_epi_confirmed-count/linelist_deduplicated.xlsx`
  exists, read its `linelist` sheet instead of the processed workbook's `linelist` sheet.
  It is the same line list with duplicate records of the same person removed and names
  dropped (`B2_epi_confirmed-count`). Say which one was used. Other sheets still come from
  the processed workbook.
- Processed `linelist`: `case_type`, `date_test`, `ward`, `health_zone`.
- Last day: 28 April 2026. Suspected cases have no result.

## Tools and resources

- R, `readxl`, `binom.test()` for a Clopper-Pearson 95% interval.

## Instructions

1. Tested rows are `case_type` Confirmed case or Not a case, with a
   `date_test` on or before 28 April 2026. Positive tests are confirmed.
   Positivity = confirmed / tested.
2. Report the overall estimate and interval. Count suspected cases and
   tested rows missing `date_test` separately. Do not put them in the
   denominator.
3. Repeat by week of `date_test`, by ward, and by health zone. If a stratum
   has zero tested rows, leave the proportion blank.
4. Say that a rising positivity can mean more infection or a change in who
   is tested. Do not choose one explanation without the epidemic curve and
   the case counts.

## Outputs

- `outputs/descriptive-epi/lab-positivity/positivity.csv`: `stratum_type`,
  `stratum`, `positive`, `tested`, `positivity`, `low`, `high`,
  `suspected_not_tested`. Proportions, not percentages.
- `positivity.md` with the definition and the overall interval.

## Success criteria

- Overall positive plus the implied negatives equal tested.
- Suspected cases are outside the denominator.
- Each interval contains its estimate.

## Limitations and human review

- Testing policy is not recorded. A person should read positivity next to
  the number tested, not as a standalone severity measure.
