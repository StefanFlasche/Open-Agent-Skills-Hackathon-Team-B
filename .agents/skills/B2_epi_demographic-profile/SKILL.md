---
name: B2_epi_demographic-profile
description: >-
  Describes confirmed and suspected cases by age group and sex, with
  missing age and sex kept visible. Writes a CSV. Use for a demographic
  profile, age-sex distribution, or who is affected.
---

# Demographic profile

Describe the people in the line list. Do not estimate rates here; population
denominators belong to the attack-rate skill.

## Inputs

- De-duplicated line list: if `outputs/descriptive-epi/B2_epi_confirmed-count/linelist_deduplicated.xlsx`
  exists, read its `linelist` sheet instead of the processed workbook's `linelist` sheet.
  It is the same line list with duplicate records of the same person removed and names
  dropped (`B2_epi_confirmed-count`). Say which one was used. Other sheets still come from
  the processed workbook.
- Processed `linelist`: `case_type`, `age`, `sex`, `outcome`.
- Age groups match sheet `population`: `0-4`, `5-14`, `15-64`, `65+`.
- Sex is recorded as `f` and `m`, not gender. Do not copy names.

## Tools and resources

- R and `readxl`. No model.

## Instructions

1. Restrict the profile to confirmed and suspected cases. Count "Not a case"
   only as an exclusion.
2. Assign age 0–4, 5–14, 15–64, and 65 and over. Missing or negative age is
   its own row. Do not impute.
3. Label `f` as Female and `m` as Male. Any other value, including blank, is
   Missing.
4. For confirmed and for suspected, report counts and the percent of that
   case type in each age group and each sex. Give median and interquartile
   age among non-missing ages.
5. Cross-tabulate age group by sex for confirmed cases, with a Missing row
   and a Missing column.
6. Count deaths in each age and sex cell, but leave the fatality ratio to
   the case-fatality skill.

## Outputs

- `outputs/descriptive-epi/demographic-profile/age_sex.csv`: `case_type`,
  `age_group`, `sex`, `n`, `percent_of_case_type`, `deaths`, `median_age`.
  `median_age` is repeated on each row of that case type. `percent_of_case_type`
  is a percent of the case type, one decimal is fine in the report; store
  the percent number, not a proportion, and say which in the report.
- `outputs/descriptive-epi/demographic-profile/demographic_profile.md`
  with the medians and the missing counts.

## Success criteria

- Age groups plus Missing sum to the confirmed count, and the same for
  suspected.
- Female, Male, and Missing sum to the same totals.
- No age is imputed.

## Limitations and human review

- The census is not split by sex, so this profile cannot become a
  sex-specific attack rate.
- Missing age is large enough that the age pattern can shift if the missing
  rows differ from the rest.
