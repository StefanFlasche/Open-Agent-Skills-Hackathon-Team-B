---
name: B2_epi_confirmed-count
description: >-
  Counts distinct confirmed cases after removing duplicate records, compares
  the count with the official total, and writes a de-duplicated line list
  that the other B2 skills use as their denominator. Writes a CSV. Use when
  asked how many confirmed cases there are, for the confirmed case count or
  total, or before any B2 analysis that counts people in the line list.
---

# Confirmed case count

Count **distinct people** who are confirmed cases, not rows. The processed
line list still holds duplicate records of the same person: exact copies,
copies with a blank id, name or field, and re-registrations under a new id.
Counting rows over-counts every denominator downstream. This skill runs
first in `B2_epi_descriptive-epi` and hands the other skills one
de-duplicated line list.

## Inputs

- Required: `data-scenario-B/processed/outbreak_data_processed_2026-04-29.xlsx`,
  sheet `linelist`, classification column `case_type`. Do not use the raw
  workbook.
- Official total for comparison: 8,642 confirmed (README scenario
  briefing). Records: 51,673; suspected 1,928; not a case 41,103.
- Last day included: 28 April 2026. Do not copy names into any output.

## Tools and resources

- `scripts/count_confirmed.py`, Python 3 with `pandas` and `openpyxl`. The
  other B2 skills use R; this one script is Python. Check first:
  `python3 -c "import pandas, openpyxl"`. If that fails, try another
  interpreter on the machine (for example `/usr/bin/python3`). Do not
  install packages without asking.
- The script never picks the answer: it lists every candidate count and the
  evidence. The choice in step 2 is yours.

## Instructions

1. Scan the workbook, from the project root:
   `python3 .agents/skills/B2_epi_confirmed-count/scripts/count_confirmed.py
   data-scenario-B/processed/outbreak_data_processed_2026-04-29.xlsx
   --json outputs/descriptive-epi/B2_epi_confirmed-count/scan.json`
2. Choose the candidate. Use the `linelist` sheet and `case_type`: the
   data dictionary says the line list holds one row per validated alert.
   Ignore candidates on `contacts`, `serosurvey`, `alerts` or other
   secondary sheets (`looks_like_secondary_sheet: true`): a contact who
   became a case or a seropositive participant is not a line-list case.
   Check `values_counted` against `value_profile`: only `Confirmed case`
   should be counted.
3. Run the count with the chosen candidate:
   `python3 .agents/skills/B2_epi_confirmed-count/scripts/count_confirmed.py
   data-scenario-B/processed/outbreak_data_processed_2026-04-29.xlsx
   --sheet linelist --column case_type --official-confirmed 8642
   --json outputs/descriptive-epi/B2_epi_confirmed-count/confirmed_count.json
   --summary-csv outputs/descriptive-epi/B2_epi_confirmed-count/confirmed_count.csv
   --export-linelist outputs/descriptive-epi/B2_epi_confirmed-count/linelist_deduplicated.xlsx
   --export-dir outputs/descriptive-epi/B2_epi_confirmed-count/rows`
4. Report `confirmed_unique` as the count. Duplicates are removed in three
   layers, from certain to probable:
   - exact copies;
   - copies sharing an id or a name that agree on sex, age, place and
     dates and do not conflict on id, name, outcome or hospital;
   - copies with no id and no name that agree with another record on every
     field. Report this layer separately with the alternative count
     `unique_if_no_identifier_rows_kept_separate`.
5. Re-registrations under a new id are flagged, not merged
   (`possible_reregistrations_new_id`). They share name, sex, age and place
   but have a different id and usually different dates, for example a
   second record created from a death notification. Look at the examples in
   `confirmed_count.json`: a later record whose reporting date equals its
   outcome or admission date looks like a re-registration; unrelated dates
   look like namesakes. Report the alternative count beside the headline.
6. Compare with the official total (`difference_from_official`). If the
   count is higher by about the number of possible re-registrations, say
   that is the likely cause. If the difference is not explained, say so;
   do not force a match.
7. If `blocks_skipped_too_large` is not zero, say that the near-duplicate
   search did not cover those rows.
8. Check the de-duplicated line list: `class_records_deduplicated` gives
   records by `case_type`. Compare each with the README totals.

## Outputs

All in `outputs/descriptive-epi/B2_epi_confirmed-count/`:

- `confirmed_count.csv`, columns `measure`, `stratum`, `value`, `notes`:
  the headline `confirmed_unique`, every duplicate layer, the alternative
  counts, the official comparison, and rows and de-duplicated records by
  `case_type`.
- `linelist_deduplicated.xlsx`, sheet `linelist`: the whole line list (all
  classifications) after the same de-duplication, with name columns
  removed. Same columns and types as the source sheet otherwise, so R code
  that reads the source sheet reads this file unchanged. Two records are
  never merged if their `case_type` differs.
- `confirmed_count.json`: the full scan, with the examples of possible
  re-registrations.
- `rows/`: the de-duplicated confirmed rows and the possible
  re-registrations, without names, for counts by place or week.
- `confirmed_count.md`: the count first, then its provenance, in this form:

```
Confirmed cases: 8,642

- Source: sheet "linelist", column "case_type" = "Confirmed case"
- Rows matching: 8,852; duplicates removed: 210 (77 exact copies, 129
  partial copies sharing an id or name, 4 copies with no id or name;
  keeping those 4 separate gives 8,646)
- Possible re-registrations under a new id: 0
- Official total: 8,642 (README); difference 0
- Not counted: Suspected (1,928), Not a case (41,102), after de-duplication
```

## Success criteria

- `confirmed_unique` is reported with the rows matched, each duplicate
  layer and the alternative counts, and they add up.
- The difference from the official total is reported and explained, or
  stated as unexplained.
- `linelist_deduplicated.xlsx` exists, has sheet `linelist`, and contains
  no name column.
- No personal names appear in any file in the output folder.

## Limitations and human review

- The second and third duplicate layers and the re-registration flag are
  inferences. A person should spot-check merged pairs when
  `near_duplicates_removed` is a large share of rows, and decide on the
  flagged re-registrations by looking up the ids in the source.
- Records missing name, sex, age or place cannot be checked for
  re-registration (`rows_not_checked_for_reregistration`).
- The count is of confirmed cases in the extract. It is not an estimate of
  infections.
