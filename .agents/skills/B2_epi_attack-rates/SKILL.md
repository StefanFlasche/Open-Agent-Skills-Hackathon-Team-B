---
name: B2_epi_attack-rates
description: >-
  Estimates cumulative and recent attack rates for confirmed and suspected
  cases by ward, health zone, and age group. Writes CSVs. Use for attack
  rate, incidence, real-time incidence, or cases per population.
---

# Attack rates

Report how much of each population has been detected as a case by the
extract date, and how much was detected in the last seven days. These are
crude cumulative and recent incidence proportions, not reproduction numbers.

## Inputs

- De-duplicated line list: if `outputs/descriptive-epi/B2_epi_confirmed-count/linelist_deduplicated.xlsx`
  exists, read its `linelist` sheet instead of the processed workbook's `linelist` sheet.
  It is the same line list with duplicate records of the same person removed and names
  dropped (`B2_epi_confirmed-count`). Say which one was used. Other sheets still come from
  the processed workbook.
- Processed `linelist` (`case_type`, `date_onset`, `ward`, `health_zone`,
  `age`) and sheet `population` (`ward`, `age_group`, `population`).
- `data-scenario-B/processed/areas.geojson` if a ward is missing from the
  population sheet. Prefer the population sheet for age-specific denominators.
- Last day: 28 April 2026. Recent window: 22–28 April 2026 inclusive.

## Tools and resources

- R and `readxl`. Population totals are sums of the census rows.

## Instructions

1. Numerators: confirmed cases, and confirmed plus suspected. "Not a case"
   is not a numerator. A case with no onset date is in the cumulative count
   and out of the seven-day count; say how many.
2. Denominators: ward population is the sum of `population` across age
   groups. Zone population is the sum of its wards. Age-specific rates use
   the same age bands as the census. There is no sex-specific population,
   so do not invent a sex-specific attack rate.
3. Attack rate = cases / population. Also report cases per 100,000
   population. Give a Clopper-Pearson 95% interval with `binom.test()`
   using cases as successes and population as trials. If cases exceed
   population, do not call `binom.test()`; report the counts and flag the row.
4. Cumulative uses all included cases. The seven-day rate uses onset on
   22–28 April 2026 only. Label both as detected cases, not infections.
5. Join ward names carefully. Report wards present in only one source.

## Outputs

- `outputs/descriptive-epi/attack-rates/attack_rates.csv`: `stratum_type`
  (`city`, `zone`, `ward`, `age`), `stratum`, `population`,
  `confirmed_cumulative`, `confirmed_7day`, `suspected_cumulative`,
  `confirmed_attack`, `confirmed_low`, `confirmed_high`,
  `confirmed_per_100k`, `incl_suspected_attack`, `incl_suspected_low`,
  `incl_suspected_high`. Rates are proportions.
- `outputs/descriptive-epi/attack-rates/attack_rates.md` with the city
  totals and the seven-day window.

## Success criteria

- City population equals the sum of ward populations and is about 857,900.
- Confirmed cumulative cases across wards equal confirmed cases with a
  non-missing ward.
- Every reported interval contains its point estimate.

## Limitations and human review

- Undetected infections are absent, so this is lower than an infection attack rate.
- Seven days is short. Do not read a low recent rate as the outbreak ending
  without the epidemic curve.
