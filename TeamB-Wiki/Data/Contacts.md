# Contacts

Sheet `contacts`: people named as contacts by notified cases, as recorded by the contact-tracing team. 6,354 rows, one per contact. No duplicates. Identical in the raw and processed files.

> [!CAUTION]
> This sheet is names from end to end (`from`, `to`). Treat it as personal data. Only aggregates leave this sheet.

[[_TOC_]]

## Shape

| | Value |
|---|---|
| Contacts | 6,354 (every `to` name appears once) |
| Cases who named at least one contact | 4,470 |
| Contacts per naming case | Mean 1.4, median 1, maximum 11 |
| First contact dates | 6 March to 27 April 2026 |
| Blanks | `date_last_contact` in 459 rows (7.2%); `date_vaccination` blank where not vaccinated |

Only confirmed and suspected cases name contacts. No `from` name matches a "Not a case" record.

## Status

| `status` | Contacts | Share |
|---|---|---|
| under_followup | 4,980 | 78.4% |
| lost_to_followup | 625 | 9.8% |
| case | 582 | 9.2% |
| unknown | 167 | 2.6% |

`was_case` is True exactly when `status` is `case`. There is no status for "completed follow-up without becoming a case".

## Coverage of contact tracing

| Measure | Value | Reading |
|---|---|---|
| Contacts listed per confirmed case | 0.74 (6,354 ÷ 8,640) | Low. Each case is likely to have had more than one contact. |
| Naming cases relative to confirmed cases | About 52% (4,470 ÷ 8,640) | Roughly half of confirmed cases have any contact listed. The naming cases also include some suspected cases, so the true share of confirmed cases is a little lower. |
| Contacts listed by week of first contact | 186, 576, 1,486, 2,519, 1,524 in weeks 13 to 17 | Rising with the outbreak. Week 17 is incomplete, as contacts are listed after the case is reported. |

By ward, contacts per confirmed case ranges from 0.6 (Lilo) to 1.0 (Nosbelli), with no ward doing markedly better. Contact tracing is thin everywhere.

## Follow-up that never closes

Days since last contact, as of 28 April (using first contact where last contact is blank):

| Days since last contact | Under follow-up | Lost | Became case | Unknown |
|---|---|---|---|---|
| 0 to 7 | 2,707 | 370 | 177 | 95 |
| 8 to 14 | 1,432 | 149 | 232 | 50 |
| 15 to 21 | 587 | 64 | 120 | 18 |
| 22 or more | 254 | 42 | 53 | 4 |

**841 contacts are still "under follow-up" more than 14 days after their last contact**, 254 of them more than three weeks after. Onset follows first contact by 1 to 13 days in this outbreak, so most of these people are past the point where they could become cases. Either follow-up is not being closed in the register, or the follow-up period is long. This is [open question Q1](../Project/Open-Questions.md).

For a SitRep this means "contacts under follow-up" overstates the active workload. A better figure is contacts under follow-up whose last contact was within the last 14 days: about 4,139.

## Who becomes a case

582 of 6,354 contacts (9.2%) became notified cases.

| Group | Contacts | Became cases |
|---|---|---|
| Age 0 to 4 | 595 | 19.2% |
| Age 5 to 14 | 1,369 | 15.6% |
| Age 15 to 64 | 3,962 | 5.7% |
| Age 65 and over | 428 | 7.0% |
| Vaccinated before first contact | 877 | 6.2% |
| Not vaccinated before first contact | 5,477 | 9.6% |

- **Child contacts become cases about three times as often as adult contacts**, matching the age pattern in the line list.
- 9.2% understates true infection among contacts. The [serosurvey](Serosurvey.md) found antibodies in 27% of contacts tested, most of whom were never notified.
- Recent contacts have not had time to become cases, so the 9.2% will rise.

## Exposure

| Measure | Value |
|---|---|
| Duration of contact (first to last) | Median 6 days (middle half 4 to 7), maximum 17 |
| Contacts vaccinated at any time | 1,354 (21.3%) |

## Linking to the line list

Linking is by name only.

| Link | Result |
|---|---|
| `from` → `linelist.case_name` | 4,201 of 4,470 naming cases found (94%). The rest are probably line list records whose name was blanked. |
| `to` → `linelist.case_name` for contacts with `was_case` True | 551 of 582 found (95%) |
| `to` → `linelist.case_name` for contacts with `was_case` False | 1 found, likely a shared name |

Names are not unique in the line list (54 names are shared by two records), so a small share of links will attach to the wrong person. Treat any chain-of-transmission analysis as approximate.

The line list has its own source-contact dates for 953 records, which is more than the 582 contacts who became cases. The two do not correspond one-to-one.

## By place

`ward` and `health_zone` here are the **naming case's**, not the contact's.

| Health zone | Contacts | Became cases | Lost to follow-up |
|---|---|---|---|
| Lifelo | 1,820 | 163 (9.0%) | 180 (9.9%) |
| Mita | 1,697 | 186 (11.0%) | 167 (9.8%) |
| Renren | 1,044 | 94 (9.0%) | 98 (9.4%) |
| Renna | 997 | 82 (8.2%) | 106 (10.6%) |
| Ostan | 796 | 57 (7.2%) | 74 (9.3%) |

Dabel (1,108 contacts) and Ilvelko (1,056) account for a third of all contacts.

## What a SitRep can take from this sheet

| Indicator | Definition | Caveat |
|---|---|---|
| Contacts listed, cumulative and in period | Rows, by `date_first_contact` | Recent weeks incomplete |
| Contacts per case | Contacts ÷ confirmed cases | A coverage measure; low is bad |
| Contacts under active follow-up | `under_followup` with last contact in the last 14 days | Our definition; no official follow-up period given |
| Lost to follow-up | `lost_to_followup` ÷ all contacts | 9.8% |
| Contacts who became cases | `was_case` ÷ all contacts | Understates infection |
