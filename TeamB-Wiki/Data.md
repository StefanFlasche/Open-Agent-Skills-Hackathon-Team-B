# Data

Everything we know about the Scenario B sample data. Profiled on 10 December 2026 from the files in `Open-Agent-Skills-Hackathon-Team-B/data-scenario-B/`. All figures can be regenerated with `_tools/profile_data.py` (see the [Wiki Guide](Wiki-Guide.md#regenerating-the-data-figures)).

## Start here

| If you want to... | Read |
|---|---|
| See the outbreak in numbers | [Epi Snapshot](Data/Epi-Snapshot.md) |
| Avoid the mistakes this data invites | [Analytical Pitfalls](Data/Analytical-Pitfalls.md) |
| Know what is wrong with the files and how to handle it | [Data Quality](Data/Data-Quality.md) |
| Look up a column | [Data Dictionary](Data/Data-Dictionary.md) |

## Files

| File | Size | Contents |
|---|---|---|
| `processed/outbreak_data_processed_2026-04-29.xlsx` | 4.1 MB | 9 sheets. **The file our skill uses.** |
| `raw/outbreak_data_2026-04-29.xlsx` | 4.0 MB | Same 9 sheets, same row counts. Only the line list differs from the processed file. For Domain 1. |
| `processed/areas.geojson`, `raw/areas.geojson` | 111 KB | 30 ward boundaries. The two copies are byte-identical. |
| `processed/health_zones.geojson`, `raw/health_zones.geojson` | 60 KB | 5 health zone boundaries. The two copies are byte-identical. |

## Sheets in the workbook

| Sheet | Rows | One row is | Period covered | Page |
|---|---|---|---|---|
| `linelist` | 52,957 (about 51,673 distinct records) | A validated alert (a person) | Onset 2 March to 28 April 2026 | [Line List](Data/Line-List.md) |
| `alerts` | 1,740 | A ward on a day (30 wards × 58 days) | 2 March to 28 April | [Alerts](Data/Alerts.md) |
| `vaccinations` | 1,080 | A ward on a day (30 wards × 36 days) | 24 March to 28 April | [Vaccinations](Data/Vaccinations.md) |
| `contacts` | 6,354 | A contact named by a case | First contact 6 March to 27 April | [Contacts](Data/Contacts.md) |
| `serosurvey` | 542 | A contact who gave a blood sample | Sampled 25 March to 28 April | [Serosurvey](Data/Serosurvey.md) |
| `facilities` | 30 | A hospital (one per ward) | Static | [Reference Sheets](Data/Reference-Sheets.md) |
| `population` | 120 | A ward and age group (30 × 4) | Census | [Reference Sheets](Data/Reference-Sheets.md) |
| `mobility` | 900 | An origin ward and destination ward (30 × 30) | Static estimate | [Reference Sheets](Data/Reference-Sheets.md) |
| `data_dictionary` | 68 | A sheet or column description | | [Data Dictionary](Data/Data-Dictionary.md) |

## How the sheets relate

::: mermaid
graph TD
  LL[linelist<br/>one row per validated alert]
  AL[alerts<br/>ward x day counts]
  VX[vaccinations<br/>ward x day doses]
  CT[contacts<br/>named by cases]
  SS[serosurvey<br/>sample of contacts]
  FA[facilities<br/>hospital per ward]
  PO[population<br/>ward x age group]
  MO[mobility<br/>ward x ward]
  GEO[areas.geojson<br/>health_zones.geojson]

  AL -->|validated alerts become records| LL
  LL -->|case_name = from| CT
  CT -->|to = case_name when the contact becomes a case| LL
  CT -->|to + from = contact_name + named_by| SS
  LL -->|hospital| FA
  LL -->|ward| PO
  VX -->|ward| PO
  AL -->|ward| PO
  PO -->|ward| GEO
  MO -->|origin, destination = ward| PO
:::

**Join keys**

| From | To | Key | Reliability |
|---|---|---|---|
| Any sheet | Any sheet | `ward` (30 values), `health_zone` (5 values) | Complete and consistent in the processed file. Every ward belongs to exactly one health zone. |
| `linelist` | `facilities` | `hospital` | Exact. Hospital names are "{ward} Hospital". |
| `contacts.from` | `linelist.case_name` | Name | 94% of the 4,470 naming cases match a line list name. The rest are lost to blank names. Names are not unique: 54 names belong to two different records. |
| `contacts.to` | `linelist.case_name` | Name | 551 of the 582 contacts who became cases are found. |
| `serosurvey` | `contacts` | `contact_name` + `named_by` = `to` + `from` | 542 of 542 match. |

There is **no identifier that links people across sheets**. Linking is by name only, and `id` exists only in the line list (and is blank for 6% of records).

## Timeline

| Date (2026) | Event |
|---|---|
| 2 March (Monday, ISO week 10) | First day in the alerts sheet and the line list |
| 6 March | Earliest onset among confirmed cases, in Dabel |
| 13 March | First confirmed case reported |
| 24 March | Vaccination starts, in 6 wards |
| 25 March | First serosurvey sample |
| 7 April | Vaccination running in all 30 wards |
| 28 April (Tuesday, ISO week 18) | Last day covered by the extract |
| 29 April, morning | Extract taken |

## Pages in this section

| Page | What it covers |
|---|---|
| [Data Dictionary](Data/Data-Dictionary.md) | Every column: description, type, observed values, missingness |
| [Data Quality](Data/Data-Quality.md) | Duplicates, blanks, raw versus processed, reconciliation with the brief |
| [Epi Snapshot](Data/Epi-Snapshot.md) | Reference figures for the outbreak as of 28 April |
| [Analytical Pitfalls](Data/Analytical-Pitfalls.md) | Mistakes this data invites, each with the evidence |
| [Line List](Data/Line-List.md) | The main table in depth |
| [Alerts](Data/Alerts.md) | Surveillance funnel by ward and day |
| [Vaccinations](Data/Vaccinations.md) | Doses and coverage |
| [Contacts](Data/Contacts.md) | Contact tracing |
| [Serosurvey](Data/Serosurvey.md) | Antibody survey of contacts |
| [Reference Sheets](Data/Reference-Sheets.md) | Facilities, population, mobility |
| [Geography](Data/Geography.md) | Wards, health zones, boundary files |
