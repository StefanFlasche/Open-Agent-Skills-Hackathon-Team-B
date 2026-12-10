# Extraction advisory: outbreak_data_2026-04-29.xlsx

Run 2026-12-10 14:32 UTC: outbreak_data_2026-04-29.xlsx. Status: **Complete**. 9 of 9 sheets extracted, 63,791 data rows. Compared with no previous run (first run).

## Needs attention

Nothing needs attention.

## Sheets

| Sheet | CSV | Rows | Columns | Visibility | Notes |
|---|---|---|---|---|---|
| `linelist` | `linelist.csv` | 52,957 | 18 | visible |  |
| `contacts` | `contacts.csv` | 6,354 | 11 | visible |  |
| `vaccinations` | `vaccinations.csv` | 1,080 | 4 | visible |  |
| `serosurvey` | `serosurvey.csv` | 542 | 9 | visible |  |
| `alerts` | `alerts.csv` | 1,740 | 6 | visible |  |
| `facilities` | `facilities.csv` | 30 | 6 | visible |  |
| `population` | `population.csv` | 120 | 3 | visible |  |
| `mobility` | `mobility.csv` | 900 | 3 | visible |  |
| `data_dictionary` | `data_dictionary.csv` | 68 | 3 | visible |  |

## Changes since the previous run

First run: this run is the reference for the next one.

## Column notes

- `linelist`
  - `id`: 48,939 number(s) stored as text.
  - `id`: 306 text value(s) start or end with spaces.
  - `case_type`: 57 text value(s) start or end with spaces.
  - `sex`: 230 text value(s) start or end with spaces.
  - `age`: 48,538 number(s) stored as text.
  - `ward`: 199 text value(s) start or end with spaces.
  - `date_onset`: 50,128 date(s) stored as text.
  - `date_reporting`: 49,948 date(s) stored as text.
  - `date_test`: 50,985 date(s) stored as text.
  - `date_admission`: 2,109 date(s) stored as text.
  - `outcome`: 192 text value(s) start or end with spaces.
  - `date_outcome`: 41,764 date(s) stored as text.
  - `date_first_contact`: 918 date(s) stored as text.
  - `date_last_contact`: 929 date(s) stored as text.
- `facilities`
  - `longitude`: 30 number(s) stored as text.
  - `latitude`: 30 number(s) stored as text.

## Rerun

From the project root:

```bash
Rscript scripts/extract_workbook.R data-scenario-B/raw
```

Counts and names of sheets and columns only. This file never contains cell values.
