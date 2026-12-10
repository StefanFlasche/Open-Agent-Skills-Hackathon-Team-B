# Reference Sheets

Three small sheets that describe the setting, not the outbreak: `facilities`, `population` and `mobility`. All are complete, have no duplicates, and are identical in the raw and processed files.

[[_TOC_]]

## Population

Sheet `population`: census population by ward and age group. 120 rows = 30 wards × 4 age groups.

| Age group | Population | Share |
|---|---|---|
| 0-4 | 87,253 | 10.2% |
| 5-14 | 189,635 | 22.1% |
| 15-64 | 523,342 | 61.0% |
| 65+ | 57,670 | 6.7% |
| **Total** | **857,900** | |

Things to know:

- **Every ward has the same age structure.** The shares above hold in each ward to within rounding, so age-standardising between wards changes nothing.
- The total is 857,900. The brief says 858,000, which is this figure rounded.
- Ward totals equal the `population` property in `areas.geojson`.
- The age groups are coarse. To compute rates, line list ages must be grouped the same way: 0 to 4, 5 to 14, 15 to 64, 65 and over.
- There is no breakdown by sex.

Ward and health zone populations are listed on [Geography](Geography.md).

## Facilities

Sheet `facilities`: one hospital per ward, with the beds set aside for the outbreak. 30 rows.

| | Value |
|---|---|
| Hospitals | 30, one per ward, named "{ward} Hospital" |
| Referral hospital | Ilvelko Hospital (242 beds). It also admits cases from other wards. |
| Local hospitals | 29, with 4 to 86 beds |
| Total outbreak beds | 840 |
| Coordinates | `longitude` and `latitude`, **stored as text**; fictional |

Across the city there is about 1 outbreak bed per 1,000 residents. By ward it ranges from about 0.35 per 1,000 (Tabar) to about 3 per 1,000 (Ilvelko and Feka).

### Hospital capacity

The line list has no discharge date, so occupancy cannot be measured directly. A rough estimate is the number of people with a hospital recorded and neither an outcome nor an outcome date, as of 28 April.

| Hospital | Type | Beds | Estimated in hospital | Estimate ÷ beds | Ever admitted |
|---|---|---|---|---|---|
| Ilvelko | referral | 242 | 269 | 111% | 668 |
| Dabel | local | 86 | 70 | 81% | 233 |
| Kopolko | local | 55 | 54 | 98% | 148 |
| Ostsa | local | 42 | 40 | 95% | 112 |
| Lira | local | 39 | 41 | 105% | 102 |
| Feostfe | local | 33 | 23 | 70% | 87 |
| Mimo | local | 31 | 24 | 77% | 80 |
| Vakir | local | 29 | 27 | 93% | 75 |
| Anrentor | local | 27 | 24 | 89% | 69 |
| Veil | local | 24 | 27 | 112% | 62 |
| Barko | local | 22 | 22 | 100% | 55 |
| Dukir | local | 18 | 16 | 89% | 45 |
| Umanve | local | 18 | 12 | 67% | 46 |
| Velbelfe | local | 17 | 9 | 53% | 41 |
| Renlo | local | 15 | 18 | 120% | 36 |
| Sanos | local | 15 | 7 | 47% | 36 |
| Lilo | local | 15 | 11 | 73% | 36 |
| Sakari | local | 15 | 11 | 73% | 37 |
| Marte | local | 13 | 3 | 23% | 30 |
| Feumlo | local | 11 | 12 | 109% | 24 |
| Tabar | local | 11 | 7 | 64% | 26 |
| Zenmisa | local | 10 | 9 | 90% | 23 |
| Nosmi | local | 8 | 10 | 125% | 16 |
| Koli | local | 8 | 5 | 62% | 18 |
| Nosbelli | local | 7 | 5 | 71% | 13 |
| Pollitor | local | 7 | 4 | 57% | 14 |
| Torve | local | 7 | 7 | 100% | 15 |
| Vami | local | 6 | 2 | 33% | 12 |
| Dateri | local | 5 | 2 | 40% | 8 |
| Feka | local | 4 | 2 | 50% | 7 |
| **All** | | **840** | **773** | **92%** | **2,174** |

The 773 are 570 confirmed, 129 suspected and 74 classified "Not a case".

What this suggests:

- **Outbreak beds are close to full across the city**, and the estimate exceeds capacity at the referral hospital and five local hospitals (Lira, Veil, Renlo, Feumlo, Nosmi).
- **Admissions are rising steeply**: 144, 379 and 670 confirmed or suspected admissions in the weeks of 6, 13 and 20 April.
- Of 668 people ever admitted to Ilvelko Hospital, 365 live in other wards.

> [!WARNING]
> Treat the estimate as a warning sign, not a bed count. `date_outcome` records death or recovery, which may not be the day a bed was freed. About 5% of outcomes are blanked at random, so some of the 773 have left. "Beds" are only those set aside for the outbreak. A SitRep should say the figure needs checking against hospital returns. See [pitfall 9](Analytical-Pitfalls.md#9-bed-occupancy-from-the-line-list).

## Mobility

Sheet `mobility`: an estimate of how residents of each ward mix. For each origin ward, the share of its residents' contacts outside the household that are with residents of each destination ward. 900 rows = 30 × 30.

| | Value |
|---|---|
| Rows per origin | 30, including the origin itself |
| Shares for one origin | Sum to 1 |
| Within-ward share | **0.7691 for every ward** |
| Largest between-ward share | 0.069 (Ostsa residents' contacts with Dabel residents) |
| Zero shares | 8 pairs |

So 77% of non-household contacts are within a person's own ward and 23% are spread across the other 29.

### Where contacts flow

Destinations ranked by the total share they receive from other wards:

| Destination | Sum of shares received from the other 29 wards |
|---|---|
| Ilvelko | 0.74 |
| Kopolko | 0.58 |
| Lira | 0.51 |
| Feostfe | 0.47 |
| Dabel | 0.38 |
| Anrentor | 0.38 |
| Mimo | 0.38 |
| Vakir | 0.32 |

Ilvelko is the hub: residents of other wards direct more of their outside contact there than anywhere else. It is also the most populous ward and has the referral hospital.

Largest single flows:

| Origin | Destination | Share |
|---|---|---|
| Ostsa | Dabel | 0.069 |
| Sakari | Ilvelko | 0.059 |
| Feka | Ostsa | 0.056 |
| Vami | Mimo | 0.054 |
| Zenmisa | Mimo | 0.054 |
| Torve | Feostfe | 0.054 |
| Koli | Mimo | 0.052 |
| Barko | Ilvelko | 0.052 |
| Feumlo | Feostfe | 0.050 |

### Use in a SitRep

Limited. Mobility is mainly an input for modelling spread between wards (Domain 3). For reporting, it supports one kind of statement: which unaffected or lightly affected wards are most connected to heavily affected ones. For example, Ostsa residents mix most with Dabel, and Feka residents with Ostsa and Dabel; all three wards have high case rates.

The matrix is not symmetric and is a share, not a count of trips. Do not describe it as "travel".
