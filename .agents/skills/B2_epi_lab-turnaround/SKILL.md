---
name: B2_epi_lab-turnaround
description: >-
  Estimates laboratory turnaround from the available dates. The line list
  has a test date but no separate sample-collection date. Writes a CSV.
  Use for lab turnaround, test turnaround, or time from sampling to
  confirmation.
---

# Laboratory turnaround

The board asks for time from sampling to laboratory confirmation and for
test turnaround. The data dictionary defines `date_test` as the date the
sample was tested. There is no sampling date. Do not invent one.

## Inputs

- De-duplicated line list: if `outputs/descriptive-epi/B2_epi_confirmed-count/linelist_deduplicated.xlsx`
  exists, read its `linelist` sheet instead of the processed workbook's `linelist` sheet.
  It is the same line list with duplicate records of the same person removed and names
  dropped (`B2_epi_confirmed-count`). Say which one was used. Other sheets still come from
  the processed workbook.
- Processed `linelist`: `case_type`, `date_reporting`, `date_onset`,
  `date_test`, `health_zone`. Last day 28 April 2026.

## Tools and resources

- R and `readxl`. Report medians. A gamma fit with `fitdistrplus` is
  optional and only if at least 20 positive delays exist.

## Instructions

1. State in the first sentence of the report that sampling date is absent,
   so turnaround is proxied by test date minus reporting date.
2. Among confirmed cases with both dates, `date_test` on or after
   `date_reporting`, and `date_test` on or before 28 April 2026, summarise
   n, median, and mean of test minus reporting. Count negative differences
   and exclude them.
3. Also summarise test minus onset for confirmed cases, as the time from
   illness to a result. Keep it in a separate column set so it is not
   called turnaround.
4. Repeat the reporting-to-test median by health zone.
5. Do not call this an incubation period or a time to death.

## Outputs

- `outputs/descriptive-epi/lab-turnaround/lab_turnaround.csv`: `stratum`,
  `n_report_to_test`, `median_report_to_test`, `mean_report_to_test`,
  `negative_report_to_test`, `n_onset_to_test`, `median_onset_to_test`.
- `lab_turnaround.md` with the missing-sampling-date limitation in the
  first paragraph.

## Success criteria

- The report says there is no sampling date.
- Medians use only non-negative delays.
- Confirmed and untested suspected cases are not mixed into the turnaround.

## Limitations and human review

- Reporting can happen after the sample was taken, so this proxy can be
  shorter than true time from collection to result. A person should not
  quote it as specimen turnaround without that caveat.
