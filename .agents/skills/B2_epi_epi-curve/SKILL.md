---
name: B2_epi_epi-curve
description: >-
  Builds daily and weekly epidemic curves by symptom onset and by reporting
  date for confirmed and suspected cases, and reports the onset-to-report
  delay as timeliness. Writes CSVs. Use for an epidemic curve, epicurve, or
  cases over time.
---

# Epidemic curve

Show when cases started and when they were reported. The board asks for the
curve by date of onset or date of reporting, and for the delay between them.

## Inputs

- De-duplicated line list: if `outputs/descriptive-epi/B2_epi_confirmed-count/linelist_deduplicated.xlsx`
  exists, read its `linelist` sheet instead of the processed workbook's `linelist` sheet.
  It is the same line list with duplicate records of the same person removed and names
  dropped (`B2_epi_confirmed-count`). Say which one was used. Other sheets still come from
  the processed workbook.
- Required: processed workbook, sheet `linelist`. Columns `case_type`,
  `date_onset`, `date_reporting`.
- Last day: 28 April 2026. Do not copy names. Do not use the raw workbook.

## Tools and resources

- R, `readxl`, and `incidence2` if it loads. A daily table from base R is
  enough if `incidence2` fails. Do not impute dates.

## Instructions

1. Keep confirmed and suspected rows separate. Leave "Not a case" off the
   curve and report how many were excluded.
2. Build an unbroken daily series from the first observed onset through
   28 April 2026, with explicit zeros. Count confirmed and suspected on
   `date_onset`. Build the same series on `date_reporting`.
3. Also write ISO weeks. Label the final week as incomplete if it does not
   contain seven days.
4. Timeliness: among confirmed cases with both dates and
   `date_reporting >= date_onset`, summarise onset-to-report delay
   (n, median, mean). Count negative delays and exclude them from the
   summary. This delay is not a time to death.
5. Count confirmed and suspected rows missing the date used for that curve.

## Outputs

- `outputs/descriptive-epi/epi-curve/epicurve_daily.csv`: `curve`
  (`onset` or `reporting`), `date`, `confirmed`, `suspected`.
- `outputs/descriptive-epi/epi-curve/epicurve_weekly.csv`: `curve`,
  `week_start`, `confirmed`, `suspected`, `complete_week` (`yes` or `no`).
- `outputs/descriptive-epi/epi-curve/reporting_delay.csv`: one row with
  `n`, `median_days`, `mean_days`, `missing_onset`, `missing_reporting`,
  `negative_delays`.
- `outputs/descriptive-epi/epi-curve/epicurve.md` stating which curve is
  the primary one (onset) and why the reporting curve is later.

## Success criteria

- Daily onset counts of confirmed cases sum to confirmed rows that have an
  onset date on or before the last day.
- Zeros are present for days with no cases. The last week is marked
  incomplete.
- The reporting delay is not described as a case fatality delay.

## Limitations and human review

- Onset is missing for some rows, so the onset curve undercounts.
- Reporting timeliness describes entry onto the line list, not clinical care.
