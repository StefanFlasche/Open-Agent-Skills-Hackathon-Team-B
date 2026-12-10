---
name: B2_epi_geographic-spread
description: >-
  Describes where confirmed cases have occurred and when each ward was
  first affected, plus contacts by the naming case's ward. Writes CSVs.
  Use for geographic spread, geographic distribution, place, or a ward map.
---

# Geographic spread and distribution

The board separates spread (where and when the outbreak reached) from
distribution (where cases are now). The "Contact" note under geography
uses the naming case's ward, because the contact's own residence is not
recorded.

## Inputs

- De-duplicated line list: if `outputs/descriptive-epi/B2_epi_confirmed-count/linelist_deduplicated.xlsx`
  exists, read its `linelist` sheet instead of the processed workbook's `linelist` sheet.
  It is the same line list with duplicate records of the same person removed and names
  dropped (`B2_epi_confirmed-count`). Say which one was used. Other sheets still come from
  the processed workbook.
- Processed `linelist`: `case_type`, `date_onset`, `ward`, `health_zone`.
- Sheet `population` and `data-scenario-B/processed/areas.geojson`
  (`ward`, `population`, `health_zone`).
- Sheet `contacts`: `ward`, `health_zone` of the naming case. Do not copy
  names.
- Last day: 28 April 2026.

## Tools and resources

- R, `readxl`. A map with `sf` is optional. The CSV is required even if
  the map is not drawn.

## Instructions

1. For each ward, from confirmed cases: first onset, last onset, number of
   confirmed cases, number with missing onset. Add suspected counts.
2. Attach population and health zone. Attack rate may be copied from
   `outputs/descriptive-epi/attack-rates/attack_rates.csv` if that file
   exists; otherwise compute confirmed cases / population and say it was
   computed here.
3. Spread: list wards in order of first confirmed onset. Count how many
   wards had their first confirmed onset in each ISO week.
4. Contacts: count contact rows by the naming case's ward. State that this
   is not where the contact lives.
5. Report wards in the map or census that have no confirmed case.

## Outputs

- `outputs/descriptive-epi/geographic-spread/ward_distribution.csv`:
  `ward`, `health_zone`, `population`, `confirmed`, `suspected`,
  `first_onset`, `last_onset`, `confirmed_per_100k`, `contacts_named`.
- `outputs/descriptive-epi/geographic-spread/ward_first_week.csv`:
  `week_start`, `wards_first_affected`.
- `geographic_spread.md`. Include a map only as an extra file
  `ward_map.png` if `sf` can read the geojson.

## Success criteria

- Every line-list ward appears, including those with missing onset.
- First-onset order uses confirmed cases only.
- No names are written.

## Limitations and human review

- Ward of residence can be wrong, and contacts are located at the naming
  case. A person should not describe the contact map as the contacts' homes.
