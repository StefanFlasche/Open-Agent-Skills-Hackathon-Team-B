# Indicator Catalogue

Definition, formula, source and caveat for each SitRep indicator, with the reference value for the 28 April 2026 cut-off. Status: **Proposed**.

The purpose is that two people, or two runs of the skill, compute the same number. If you change a definition here, the reference values on the [Epi Snapshot](../Data/Epi-Snapshot.md) need recomputing.

[[_TOC_]]

## Conventions

| Convention | Rule |
|---|---|
| Base table | Line list, de-duplicated by the [staged rule](../Data/Data-Quality.md#duplicates). 51,672 records. |
| Cut-off | End of 28 April 2026 |
| This period | The 7 days to the cut-off: 22 to 28 April |
| Previous period | The 7 days before: 15 to 21 April |
| Change | (this − previous) ÷ previous, as a percentage. Not shown when previous is under 10. |
| Week | ISO week, Monday to Sunday |
| Case | Confirmed case, unless stated |
| Not ruled out | Confirmed plus suspected |
| Population | Sheet `population`, summed over age groups for ward totals |
| Rates | Per 100,000 population, rounded to whole numbers |
| Percentages | One decimal place under 10%, whole numbers above, except where precision matters |
| Unknowns | Records with a blank grouping field are shown as "unknown", not dropped silently |

## Cases

| ID | Indicator | Definition | Source | Reference value | Caveat |
|---|---|---|---|---|---|
| C1 | Confirmed cases, cumulative | Records with `case_type` = Confirmed case | Line list | 8,640 | Brief says 8,642 |
| C2 | Confirmed cases, period | C1 with `date_reporting` in the period | Line list | 4,376 (previous 2,338; +87%) | 494 confirmed have no reporting date |
| C3 | Suspected cases | Records with `case_type` = Suspected case | Line list | 1,928 | All reported in the last 2 days; awaiting test |
| C4 | Ruled out | Records with `case_type` = Not a case | Line list | 41,104 | Not part of the outbreak; context only |
| C5 | Cumulative incidence | C1 ÷ population × 100,000 | Line list, population | 1,007 | By ward: show counts too |
| C6 | Period incidence | C2 ÷ population × 100,000 | Line list, population | 510 | |
| C7 | Wards affected | Wards with at least 1 confirmed case; and with at least 1 in the period | Line list | 30; 30 | |
| C8 | Epidemic curve | Confirmed (and suspected) by `date_onset`, daily or weekly | Line list | See [snapshot](../Data/Epi-Snapshot.md#by-week-of-onset) | Mark the last 7 to 10 days incomplete |
| C9 | Doubling time | ln 2 ÷ slope of log daily confirmed by onset, over a stated window ending at least 10 days before the cut-off | Line list | About 6 days (6 to 19 April) | Descriptive. Not a reproduction number. |

## Person

| ID | Indicator | Definition | Source | Reference value | Caveat |
|---|---|---|---|---|---|
| P1 | Cases by age group | C1 by `age` grouped 0-4, 5-14, 15-64, 65+ | Line list | 1,527 / 2,974 / 3,294 / 389; 456 unknown | |
| P2 | Age-specific incidence | P1 ÷ population in age group × 100,000 | Line list, population | 1,750 / 1,568 / 629 / 675 | Excludes unknown age, so slightly low |
| P3 | Median age | Median `age` of confirmed cases | Line list | 13 (middle half 6 to 30) | |
| P4 | Cases by sex | C1 by `sex` | Line list | 4,249 f / 3,897 m; 494 unknown | No population by sex, so no rates |

## Severity

| ID | Indicator | Definition | Source | Reference value | Caveat |
|---|---|---|---|---|---|
| S1 | Deaths, cumulative | `outcome` = died among confirmed and suspected | Line list | 120 (116 + 4) | Brief says 122 |
| S2 | Deaths, period | S1 with `date_outcome` in the period | Line list | 69 (previous 30) | 8 deaths have no date |
| S3 | Admissions, cumulative | `hospital` not blank, among confirmed and suspected | Line list | 1,474 | Use `hospital`, not `date_admission` |
| S4 | Admissions, period | S3 with `date_admission` in the period | Line list | 617 (previous 461) | 82 of these admissions have no date |
| S5 | Share admitted | Confirmed with `hospital` ÷ C1 | Line list | 15.2% | |
| S6 | Fatality, all confirmed | Confirmed deaths ÷ C1 | Line list | 1.3% | Understates: 44% of outcomes not recorded |
| S7 | Fatality, resolved | Confirmed deaths ÷ confirmed with `outcome` recorded | Line list | 2.4% | Biased by timing of outcomes; report with S6 or not at all |
| S8 | Estimated in hospital | `hospital` not blank, `outcome` and `date_outcome` both blank, any `case_type` | Line list | 773 | Rough; see [pitfall 9](../Data/Analytical-Pitfalls.md#9-bed-occupancy-from-the-line-list) |
| S9 | Estimated bed use | S8 ÷ `beds`, by hospital and overall | Line list, facilities | 92% overall; Ilvelko 111% | As S8 |

## Surveillance and laboratory

| ID | Indicator | Definition | Source | Reference value | Caveat |
|---|---|---|---|---|---|
| V1 | Alerts raised | Sum of `alerts`, cumulative and period | Alerts | 118,543; 23,030 (previous 16,907) | Includes other illnesses |
| V2 | Investigation rate | `investigated` ÷ `alerts` | Alerts | 93.4% | By ward 81.7% to 100% |
| V3 | Validation rate | `validated` ÷ `investigated` | Alerts | 58.0% | Rises as true cases rise |
| V4 | Validated alerts, period | Sum of `validated` in the period | Alerts | 15,847 (previous 10,156; +56%) | Best current trend signal |
| V5 | Wards below target | Wards with V2 under 90% | Alerts | 14 wards | 90% is our threshold; no official target given |
| V6 | Tests done | Records with `date_test` not blank | Line list | 49,744 | |
| V7 | Positivity | Confirmed ÷ (confirmed + not a case), by `date_test` or `date_reporting` | Line list | 17.4% cumulative; 47.3% for tests in the period | State the date basis |
| V8 | Awaiting test | C3 | Line list | 1,928 | |
| V9 | Onset to reporting | Median days, `date_reporting` − `date_onset`, confirmed | Line list | 4 (middle half 2 to 5) | Truncated for recent cases |
| V10 | Reporting to test | Median days, `date_test` − `date_reporting` | Line list | 1 (0 to 2) | |
| V11 | Completeness | Share of records with each key field present | Line list | Onset 94.7%, age 94.5%, sex 94.3% | Report in data notes |

## Vaccination

| ID | Indicator | Definition | Source | Reference value | Caveat |
|---|---|---|---|---|---|
| X1 | Doses, cumulative | Sum of `doses` | Vaccinations | 154,440 | |
| X2 | Doses, period | Sum of `doses` in the period | Vaccinations | 30,030 | Fixed at 4,290 a day |
| X3 | Coverage | X1 ÷ population | Vaccinations, population | 18.0% | Assumes one dose per person, whole population eligible |
| X4 | Coverage range by ward | Minimum and maximum of X3 by ward | Vaccinations, population | 10.4% (Nosmi) to 22.9% (Dabel) | |
| X5 | High incidence, low coverage | Wards in the top third for C5 and bottom third for X3 | Derived | Nosmi | Thresholds are ours |
| X6 | Days to full coverage | (population − X1) ÷ mean daily doses | Vaccinations, population | About 164 | Illustrative; assumes supply unchanged |

## Contact tracing

| ID | Indicator | Definition | Source | Reference value | Caveat |
|---|---|---|---|---|---|
| T1 | Contacts listed | Rows in `contacts` | Contacts | 6,354 | |
| T2 | Contacts per confirmed case | T1 ÷ C1 | Contacts, line list | 0.74 | Low |
| T3 | Under active follow-up | `status` = under_followup and last contact within 14 days of the cut-off | Contacts | About 4,139 | 14 days is our choice; the register shows 4,980 |
| T4 | Lost to follow-up | `status` = lost_to_followup ÷ T1 | Contacts | 9.8% (625) | |
| T5 | Became cases | `was_case` ÷ T1 | Contacts | 9.2% (582) | Understates infection |

## Context

| ID | Indicator | Definition | Source | Reference value | Caveat |
|---|---|---|---|---|---|
| K1 | Antibody-positive contacts | `result` = positive ÷ participants | Serosurvey | 26.8% (145 of 542) | Contacts only; crude |
| K2 | Infected contacts never notified | Positive with `was_case` False ÷ positive | Serosurvey, contacts | 61% (88 of 145) | Not a city-wide figure |

## Indicators we deliberately leave out

| Indicator | Why |
|---|---|
| Vaccine effectiveness | Cannot be estimated without adjusting for time and place. Domain 3. |
| Reproduction number | Needs a model and a generation interval. Domain 3. |
| Projections | Domain 3. |
| Infection fatality ratio | Needs an estimate of total infections. |
| Ward-level seroprevalence | Samples too small. |

## Checking reference values

X5 was read off the ward tables by eye. All other reference values come from `_tools/profile_output.txt`. If the skill's output differs from a reference value, first check de-duplication, then the date field used for the period, then how blanks were handled.
