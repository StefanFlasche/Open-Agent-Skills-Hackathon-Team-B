# Line List

Sheet `linelist`: one row per validated alert. This is the main table and the source of most SitRep indicators.

Column definitions are on the [Data Dictionary](Data-Dictionary.md#linelist). Reference figures are on the [Epi Snapshot](Epi-Snapshot.md). This page explains how the table behaves.

[[_TOC_]]

## Shape

| | Value |
|---|---|
| Rows as supplied | 52,957 |
| Distinct records after de-duplication | 51,672 ([method](Data-Quality.md#duplicates)) |
| Columns | 18 |
| Period | Onset and reporting dates from 2 March to 28 April 2026 |
| Duplicates | Scattered through the file, not next to each other |

## What a record is

A record is a person whose alert was investigated and passed validation. It is **not** necessarily a case. Four out of five records are other illnesses that were later ruled out by a negative test.

| `case_type` | Records | Share | Meaning |
|---|---|---|---|
| Not a case | 41,104 | 79.5% | Tested negative |
| Confirmed case | 8,640 | 16.7% | Tested positive |
| Suspected case | 1,928 | 3.7% | Not tested yet |

`case_type` follows mechanically from testing: a record is Suspected exactly when `date_test` is blank. There are no probable cases, no inconclusive results and no reclassifications in the data.

## The background of non-cases

About 760 people a day raise a validated alert and turn out not to have H5N12. This background is flat from the first day of the data:

- by week of onset, non-cases number between 5,150 and 5,370 in every complete week from 2 March to 12 April;
- it is present in every ward, roughly in proportion to population.

Consequences for reporting:

- **The total number of records says little about the outbreak.** By reporting date, non-cases outnumbered confirmed cases in every week until the last two days of the extract.
- **Positivity is the cleanest single signal of spread**: 0.2% in the week of 9 March, 44% in the week of 20 April.
- **Non-cases are a ready-made comparison group**, but only with care about time and place. See [pitfall 4](Analytical-Pitfalls.md#4-vaccine-effectiveness-from-a-crude-comparison).

## Dates and what they are for

| Column | Use it for | Watch out for |
|---|---|---|
| `date_onset` | Epidemic curve; delays | Last 7 to 10 days incomplete. 5.3% blank. |
| `date_reporting` | Recent trend; workload of the surveillance team | 5.7% blank |
| `date_test` | Laboratory workload; positivity over time | Blank means untested |
| `date_admission` | Admissions over time | Blank for 126 people who do have a hospital recorded |
| `date_outcome` | Deaths over time | Blank for 8 of the 120 deaths |
| `date_first_contact`, `date_last_contact` | Exposure window for people with a known source | Present for only 953 records |
| `date_vaccination` | Whether vaccination came before illness | Often after onset |

The order of events always holds: onset, then reporting, then test. Admission and outcome are never before onset.

## Admission

| | Confirmed | Suspected | Not a case |
|---|---|---|---|
| Records | 8,640 | 1,928 | 41,104 |
| With a hospital recorded | 1,314 (15.2%) | 160 (8.3%) | 700 (1.7%) |
| Deaths | 116 | 4 | 46 |

- **Count admissions with `hospital`**, which has no random blanks, and use `date_admission` only for timing.
- People are admitted either to **their own ward's hospital** (1,809 admissions) or to **Ilvelko Hospital**, the referral hospital (365 admissions from other wards). Nobody is admitted to another ward's local hospital.
- Admission follows onset by a median of 2 days.

## Outcome

| `outcome` | All records | Confirmed |
|---|---|---|
| recovered | 40,577 | 4,754 |
| died | 166 | 116 |
| blank | 10,929 | 3,770 |

- A blank outcome means "pending" in the data dictionary, but 2,206 records with a blank outcome have an outcome date, so the outcome exists and the cell was blanked.
- For "recovered", `date_outcome` can be before `date_reporting` (9,105 records). People were often better by the time the alert was investigated.
- **46 deaths are among records classified "Not a case".** These are people who tested negative and died, presumably of the other illness that raised the alert. The brief's count of deaths ("among alerts not ruled out") leaves them out, and so should the SitRep's headline. It is an [open question](../Project/Open-Questions.md) whether any are missed H5N12 deaths.

## Vaccination

| `vaccination_status` | All records | Confirmed |
|---|---|---|
| unvaccinated | 39,446 | 6,853 |
| vaccinated | 8,148 | 1,104 |
| blank | 4,078 | 683 |

- The status is "at any time before the extract". Being vaccinated does not mean being vaccinated before falling ill.
- Among vaccinated records with both dates: 2,605 were vaccinated before onset, 171 on the day of onset, and 4,938 after onset. Only 902 were vaccinated 14 days or more before onset.
- 8,148 line list records are vaccinated, out of 154,440 doses given in the city. The line list shows only the vaccinated people who later raised an alert.

## Source contact

953 records (856 confirmed, 97 suspected) carry dates of contact with a probable source case.

| Interval | Median | Range |
|---|---|---|
| First contact to own onset | 6 days | 1 to 13 |
| First to last contact | 6 days | 0 to 13 |
| Last contact to own onset | 0 days | 7 days before to 7 days after |

The first of these is an upper limit on the incubation period for each person, since infection happened at some point after first contact. It suggests an incubation period of a few days, consistent with influenza. A proper estimate needs interval-censored methods and belongs to Domain 3.

## Who is in the line list, and who is not

The line list holds alerts that were raised, investigated **and** validated, and whose record had been entered by the end of 28 April.

| Group | In the line list? |
|---|---|
| Infected, no symptoms or too mild to raise an alert | No |
| Raised an alert, not investigated (about 7% of alerts; up to 18% in some wards) | No |
| Investigated, failed validation (about 42% of investigated alerts) | No |
| Validated, record not yet entered (about 12,500 alerts, almost all dated 15 April or later) | No |
| Validated and entered | Yes |

The fourth row is why the alerts sheet shows 64,182 validated alerts against 51,672 line list records. See [Alerts](Alerts.md#the-gap-between-validated-alerts-and-the-line-list).

## Fields a SitRep can safely build on

| Purpose | Columns | Confidence |
|---|---|---|
| Counts by classification | `case_type` | High, after de-duplication |
| Counts by place | `ward`, `health_zone` | High; never blank |
| Trend | `date_reporting` | High for the recent period; 5.7% blank |
| Epidemic curve | `date_onset` | High before about 18 April; incomplete after |
| Age and sex | `age`, `sex` | Good; show 5% to 6% unknown |
| Admissions | `hospital` | Good |
| Deaths | `outcome`, `date_outcome` | Fair; a few deaths are lost to blanks |
| Severity ratios | `outcome` | Low; pending and blanked outcomes |
| Vaccination effect | `vaccination_status`, `date_vaccination` | Not for crude analysis |
