---
name: B2_epi_vaccination-coverage
description: >-
  Estimates vaccine doses administered per population from the register,
  and the recorded vaccination status of cases. Does not estimate vaccine
  effectiveness. Writes CSVs. Use for vaccination coverage or doses given.
---

# Vaccination coverage

Two different quantities are on the board's vaccination note. Report both,
and do not treat either as evidence that vaccination reduced transmission.

## Inputs

- De-duplicated line list: if `outputs/descriptive-epi/B2_epi_confirmed-count/linelist_deduplicated.xlsx`
  exists, read its `linelist` sheet instead of the processed workbook's `linelist` sheet.
  It is the same line list with duplicate records of the same person removed and names
  dropped (`B2_epi_confirmed-count`). Say which one was used. Other sheets still come from
  the processed workbook.
- Sheet `vaccinations`: `date`, `health_zone`, `ward`, `doses`.
- Sheet `population` for ward population.
- `linelist`: `case_type`, `vaccination_status`, `date_vaccination`,
  `date_onset`. The dictionary says status is vaccinated at any time before
  the extract, so it includes doses given after onset.
- Last day: 28 April 2026. Campaign start in this scenario is 24 March 2026.
  Check the minimum date in `vaccinations` and use that if it differs.

## Tools and resources

- R and `readxl`.

## Instructions

1. Sum doses by ward and by zone from the first register date through
   28 April 2026. Coverage proxy = cumulative doses / population, and
   doses per 100 residents. The register does not identify people, so this
   is not the percent of people vaccinated if anyone received more than one
   dose. Say that.
2. Report doses by day. If the daily total is constant, say so.
3. Among confirmed cases, count `vaccination_status` vaccinated,
   unvaccinated, and missing. Separately count how many have
   `date_vaccination` on or before `date_onset` (vaccinated before illness)
   and how many were vaccinated after onset. Missing onset or vaccination
   date stays in "timing unknown".
4. Do not estimate effectiveness, and do not adjust the case fatality ratio
   for vaccination here.

## Outputs

- `outputs/descriptive-epi/vaccination-coverage/doses_by_ward.csv`:
  `ward`, `health_zone`, `population`, `doses`, `doses_per_100`.
- `outputs/descriptive-epi/vaccination-coverage/case_vaccination.csv`:
  `case_type`, `status`, `n`.
- `outputs/descriptive-epi/vaccination-coverage/vaccination_timing.csv`:
  `timing` (`before_onset`, `after_onset`, `unknown`), `n`.
- `vaccination_coverage.md` leading with what the doses-per-100 figure is
  not.

## Success criteria

- Total doses equal the sum of the register.
- Ward doses sum to the city total.
- The report refuses a vaccine-effectiveness claim.

## Limitations and human review

- Doses per 100 residents can exceed the percent of people reached.
- Line-list status includes vaccination after onset, so it is not coverage
  at the time of infection.
