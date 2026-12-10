# Epi Snapshot

Reference figures for the outbreak as of the end of 28 April 2026. Use this page to check what a generated SitRep says.

All figures are from the processed workbook, with the line list de-duplicated to 51,672 records ([how](Data-Quality.md#duplicates)). "Last 7 days" is 22 to 28 April; "previous 7 days" is 15 to 21 April. Weeks are ISO weeks, Monday to Sunday.

[[_TOC_]]

## Headline figures

| Indicator | Cumulative | Last 7 days | Previous 7 days | Change |
|---|---|---|---|---|
| Alerts raised | 118,543 | 23,030 | 16,907 | +36% |
| Validated alerts (by date of alert) | 64,182 | 15,847 | 10,156 | +56% |
| Confirmed cases (by date of reporting) | 8,640 | 4,376 | 2,338 | +87% |
| Suspected cases awaiting test | 1,928 | | | |
| Hospital admissions, confirmed and suspected | 1,474 | 617 | 461 | +34% |
| Deaths, confirmed and suspected (by date of death) | 120 | 69 | 30 | +130% |
| Vaccine doses given | 154,440 | 30,030 | 30,030 | 0% |

Other headline values:

| Indicator | Value |
|---|---|
| Cumulative confirmed cases per 100,000 population | 1,007 |
| Wards with confirmed cases | 30 of 30, all with cases reported in the last 7 days |
| Confirmed cases admitted to hospital | 1,314 of 8,640 (15.2%) |
| Deaths among confirmed cases | 116 (plus 4 among suspected) |
| Test positivity, all tests to date | 17.4% (8,640 of 49,744) |
| Test positivity, tests done in the last 7 days | 47.3% |
| Population given a dose | 18.0% |

> [!IMPORTANT]
> The brief gives 8,642 confirmed and 122 deaths. We get 8,640 and 120 from the file. The reasons are on [Data Quality](Data-Quality.md#reconciliation-with-the-brief).

## Time

### By week of reporting

The most reliable view of the recent trend, because a record's reporting date is known as soon as it exists.

| ISO week | Starting | Confirmed | Not a case | Suspected | Positivity |
|---|---|---|---|---|---|
| 10 | 2 March | 0 | 1,781 | 0 | 0.0% |
| 11 | 9 March | 8 | 4,565 | 0 | 0.2% |
| 12 | 16 March | 23 | 5,175 | 0 | 0.4% |
| 13 | 23 March | 57 | 5,186 | 0 | 1.1% |
| 14 | 30 March | 231 | 5,305 | 0 | 4.2% |
| 15 | 6 April | 744 | 5,296 | 0 | 12.3% |
| 16 | 13 April | 1,862 | 5,373 | 0 | 25.7% |
| 17 | 20 April | 4,175 | 5,335 | 0 | 43.9% |
| 18 (2 days only) | 27 April | 1,046 | 747 | 1,825 | 58.3% |

494 confirmed cases have no reporting date and are not in this table.

Confirmed cases have more than doubled every week since mid-March. The number of alerts that turn out not to be cases has stayed at about 5,300 a week throughout.

### By week of onset

The epidemiologically correct time axis, but **the last 7 to 10 days are incomplete** because of reporting delay.

| ISO week | Starting | Confirmed | Not a case | Suspected | Note |
|---|---|---|---|---|---|
| 10 | 2 March | 3 | 5,366 | 0 | First confirmed onset 6 March |
| 11 | 9 March | 20 | 5,263 | 0 | |
| 12 | 16 March | 42 | 5,152 | 0 | |
| 13 | 23 March | 160 | 5,331 | 0 | Vaccination starts 24 March |
| 14 | 30 March | 500 | 5,285 | 3 | |
| 15 | 6 April | 1,380 | 5,362 | 19 | |
| 16 | 13 April | 2,929 | 4,755 | 242 | Starting to be incomplete |
| 17 | 20 April | 3,082 | 2,365 | 1,413 | Incomplete |
| 18 (2 days only) | 27 April | 60 | 28 | 150 | Very incomplete |

464 confirmed cases have no onset date and are not in this table.

Daily confirmed cases by onset peak at 565 on 22 April and fall to 12 on 28 April. That fall is not real: see [Analytical Pitfalls](Analytical-Pitfalls.md#1-the-recent-decline-that-is-not-a-decline).

### Speed of growth

Descriptive only. Estimating transmission is Domain 3's job.

| Series | Period | Doubling time |
|---|---|---|
| Confirmed cases by onset | 16 March to 5 April | About 4 days |
| Confirmed cases by onset | 6 to 19 April | About 6 days |
| Validated alerts above the pre-outbreak level of about 800 a day | 8 to 28 April | About 6 days |

Growth has slowed a little since early April but had not stopped by 28 April.

## Place

### By health zone

| Health zone | Population | Confirmed | Per 100,000 | Last 7 days | Previous 7 days | Suspected | Deaths |
|---|---|---|---|---|---|---|---|
| Lifelo | 184,300 | 2,613 | 1,418 | 1,125 | 705 | 441 | 47 |
| Mita | 184,700 | 2,312 | 1,252 | 1,146 | 662 | 446 | 22 |
| Renna | 134,800 | 1,272 | 944 | 741 | 327 | 332 | 17 |
| Renren | 168,300 | 1,377 | 818 | 757 | 364 | 359 | 21 |
| Ostan | 185,800 | 1,066 | 574 | 607 | 280 | 350 | 13 |
| **Kirmi City** | **857,900** | **8,640** | **1,007** | **4,376** | **2,338** | **1,928** | **120** |

Deaths are among confirmed and suspected cases. "Last 7 days" counts confirmed cases by reporting date.

### By ward

Sorted by cumulative confirmed cases.

| Ward | Health zone | Population | Confirmed | Per 100,000 | Last 7 days | Previous 7 days | Deaths | Positivity | First confirmed onset |
|---|---|---|---|---|---|---|---|---|---|
| Dabel | Lifelo | 53,100 | 1,575 | 2,966 | 594 | 433 | 26 | 38.2% | 6 Mar |
| Ilvelko | Mita | 83,900 | 1,411 | 1,682 | 685 | 393 | 12 | 24.6% | 22 Mar |
| Kopolko | Renren | 63,600 | 763 | 1,200 | 427 | 183 | 10 | 18.4% | 22 Mar |
| Ostsa | Lifelo | 38,800 | 552 | 1,423 | 266 | 141 | 12 | 24.9% | 12 Mar |
| Lira | Renna | 52,000 | 504 | 969 | 284 | 135 | 6 | 15.7% | 25 Mar |
| Feostfe | Ostan | 55,600 | 400 | 719 | 221 | 99 | 5 | 13.3% | 29 Mar |
| Vakir | Renna | 34,700 | 324 | 934 | 178 | 84 | 6 | 16.1% | 23 Mar |
| Barko | Mita | 30,400 | 317 | 1,043 | 176 | 85 | 3 | 16.4% | 14 Mar |
| Anrentor | Mita | 39,400 | 297 | 754 | 143 | 85 | 5 | 12.7% | 26 Mar |
| Veil | Ostan | 33,700 | 228 | 677 | 140 | 57 | 5 | 12.6% | 2 Apr |
| Umanve | Renren | 30,200 | 227 | 752 | 122 | 68 | 4 | 13.8% | 27 Mar |
| Sakari | Mita | 15,400 | 219 | 1,422 | 102 | 78 | 1 | 21.7% | 18 Mar |
| Mimo | Lifelo | 69,800 | 215 | 308 | 129 | 54 | 1 | 6.4% | 1 Apr |
| Lilo | Lifelo | 13,900 | 184 | 1,324 | 97 | 51 | 7 | 22.8% | 23 Mar |
| Renlo | Renna | 9,900 | 164 | 1,657 | 103 | 37 | 2 | 22.9% | 3 Apr |
| Dukir | Renren | 32,500 | 149 | 458 | 77 | 49 | 3 | 9.8% | 26 Mar |
| Velbelfe | Ostan | 28,900 | 138 | 478 | 75 | 48 | 0 | 10.0% | 4 Apr |
| Tabar | Ostan | 31,700 | 132 | 416 | 83 | 21 | 1 | 8.0% | 19 Mar |
| Feumlo | Ostan | 24,600 | 119 | 484 | 64 | 36 | 2 | 10.4% | 4 Apr |
| Sanos | Renna | 24,500 | 119 | 486 | 80 | 27 | 0 | 9.1% | 30 Mar |
| Marte | Renren | 19,800 | 110 | 556 | 70 | 27 | 3 | 11.8% | 28 Mar |
| Nosmi | Renna | 6,000 | 101 | 1,683 | 55 | 31 | 3 | 28.5% | 3 Apr |
| Pollitor | Renren | 11,600 | 65 | 560 | 26 | 17 | 1 | 11.6% | 30 Mar |
| Zenmisa | Renren | 10,600 | 63 | 594 | 35 | 20 | 0 | 11.5% | 3 Apr |
| Nosbelli | Renna | 7,700 | 60 | 779 | 41 | 13 | 0 | 14.1% | 31 Mar |
| Dateri | Ostan | 11,300 | 49 | 434 | 24 | 19 | 0 | 9.4% | 5 Apr |
| Koli | Mita | 6,800 | 44 | 647 | 26 | 14 | 1 | 12.6% | 4 Apr |
| Torve | Lifelo | 7,400 | 44 | 595 | 30 | 10 | 0 | 12.0% | 1 Apr |
| Feka | Lifelo | 1,300 | 43 | 3,308 | 9 | 16 | 1 | 27.4% | 30 Mar |
| Vami | Mita | 8,800 | 24 | 273 | 14 | 7 | 0 | 5.3% | 3 Apr |

What stands out:

- **Dabel**, where the outbreak started, has the most cases and deaths and the highest rate among sizeable wards.
- **Ilvelko**, the most populous ward and site of the referral hospital, had the most new cases in the last 7 days.
- **Feka** has the highest rate (3,308 per 100,000) but only 1,300 residents. It is also the only ward where cases fell week on week. Small numbers: treat with care.
- **Mimo** is the second most populous ward and has one of the lowest rates (308 per 100,000). Either it has been spared so far or cases are being missed; its investigation rate (87%) is among the lower ones.
- Every ward except Feka had more confirmed cases in the last 7 days than in the 7 days before.

## Person

Confirmed cases only.

| Age group | Confirmed | Per 100,000 | Admitted | Admitted % | Deaths | Deaths % of cases |
|---|---|---|---|---|---|---|
| 0 to 4 | 1,527 | 1,750 | 362 | 23.7% | 39 | 2.6% |
| 5 to 14 | 2,974 | 1,568 | 293 | 9.9% | 32 | 1.1% |
| 15 to 64 | 3,294 | 629 | 403 | 12.2% | 27 | 0.8% |
| 65 and over | 389 | 675 | 117 | 30.1% | 9 | 2.3% |
| Unknown age | 456 | | 139 | | 9 | |
| **All** | **8,640** | **1,007** | **1,314** | **15.2%** | **116** | **1.3%** |

- **Children carry this outbreak.** Median age is 13 (middle half: 6 to 30). Under-15s are 55% of confirmed cases with known age and 32% of the population. Rates in under-15s are about 2.5 times those in adults.
- **Severity is highest at both ends of the age range**: under-fives and over-65s are admitted and die at two to three times the rate of other ages.
- **Sex**: 4,249 female, 3,897 male, 494 unknown. 52% female among those known. Deaths as a share of cases are similar (1.4% female, 1.3% male).

## Severity

| Measure | Value | Caveat |
|---|---|---|
| Deaths among confirmed cases | 116 | Plus 4 among suspected cases. The total of 120 is 2 fewer than the brief states. |
| Deaths as a share of all confirmed cases | 1.3% | Too low: 3,770 confirmed cases have no outcome recorded |
| Deaths as a share of confirmed cases with an outcome | 2.4% (116 of 4,870) | Too high or too low depending on how fast deaths are recorded relative to recoveries |
| Confirmed cases admitted | 1,314 (15.2%) | |
| Deaths among admitted confirmed cases | 93 | 23 confirmed cases died without a recorded admission |
| Deaths by week of death | 1, 2, 8, 23, 53 in weeks 13 to 17; 25 in the first 2 days of week 18 | 8 deaths have no date |

## Delays

Confirmed cases. Median, with the middle half of values in brackets.

| Interval | Median (days) | Number with both dates |
|---|---|---|
| Onset to reporting | 4 (2 to 5) | 7,708 |
| Reporting to test | 1 (0 to 2) | 8,146 |
| Onset to test result | 4 (3 to 7) | 8,176 |
| Onset to admission | 2 (1 to 3) | 1,172 |
| Onset to death | 9 (7 to 12) | 101 |
| Admission to death | 8 (4 to 10) | 83 |
| Onset to recovery | 7 (4 to 10) | 4,235 |
| First contact with source to onset | 6 (4 to 7) | 840 (confirmed and suspected) |

Onset to reporting is 5% of the time 10 days or more, with a maximum of 23. By health zone the mean ranges from 3.5 days (Mita) to 4.9 days (Lifelo).

These are observed delays up to the extract date. Recent cases with long delays are not in the data yet, so the true delays are somewhat longer.

## Surveillance

| Measure | Value |
|---|---|
| Alerts raised, 2 March to 28 April | 118,543 |
| Alerts investigated | 110,704 (93.4%) |
| Investigated alerts validated | 64,182 (58.0%) |
| Alerts per day | About 1,720 in early March; 3,854 on 28 April |
| Investigation rate by health zone | Mita 99.2%, Renna 96.2%, Renren 93.8%, Ostan 89.7%, Lifelo 89.0% |
| Wards investigating every alert | Anrentor, Barko, Ilvelko, Kopolko, Renlo, Sakari |
| Wards investigating fewest | Dateri 81.7%, Feka 83.3%, Velbelfe 83.3%, Feumlo 84.1%, Ostsa 84.8% |
| Untested (suspected) records | 1,928, all reported on 27 or 28 April where the date is known |

Detail: [Alerts](Alerts.md).

## Response

| Measure | Value |
|---|---|
| Doses given, 24 March to 28 April | 154,440: exactly 4,290 every day |
| Share of population given a dose | 18.0% overall; by ward from 10.4% (Nosmi) to 22.9% (Dabel) |
| Wards vaccinating | 6 on 24 March, all 30 from 7 April |
| Contacts listed | 6,354, named by 4,470 cases |
| Contacts under follow-up | 4,980 (78%) |
| Contacts lost to follow-up | 625 (9.8%) |
| Contacts who became cases | 582 (9.2%) |
| Patients in hospital with no outcome recorded | 773, against 840 outbreak beds (rough estimate) |
| Antibody-positive among surveyed contacts | 145 of 542 (26.8%); 88 of the 145 were never notified as cases |

Detail: [Vaccinations](Vaccinations.md), [Contacts](Contacts.md), [Reference Sheets](Reference-Sheets.md#hospital-capacity), [Serosurvey](Serosurvey.md).
