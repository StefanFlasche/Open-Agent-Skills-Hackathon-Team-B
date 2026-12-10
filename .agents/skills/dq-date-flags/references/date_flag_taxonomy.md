# Date Anomaly Taxonomy and Flagging Policy

This reference defines the dataset-agnostic categories of date anomalies audited by `dq-date-flags`, the audit columns added for each record, and general epidemiological patterns that may be **plausible and must not be flagged as errors**.

## Core policy: flag-only (never modify raw dates)

Every rule in this skill operates in `flag_only` mode:
- The raw workbook is never modified.
- No date cell is overwritten, swapped, cleared, or imputed.
- Every anomaly is recorded in structured boolean/categorical audit columns alongside the unmodified raw value, keyed by `excel_row` (1-indexed Excel row number) so any downstream cleaning step or human reviewer can join back cleanly without copying personal data (`id`, `name`, or other identifying fields).

## Anomaly families

| Family | Code prefix | DQ dimension | What it catches (on any dataset) | Typical severity |
|---|---|---|---|---|
| **Format & parseability** | `FMT_` | D02 Representation | Unparseable strings or invalid calendar dates (e.g. `YYYY-02-30`), ambiguous numeric locale formats (`DD/MM/YYYY` vs `MM/DD/YYYY` where both parts `<= 12` — never guessed), unambiguous non-ISO date strings (slash or month-name formats), or mixed storage types (ISO text vs native Excel date) | `high` (unparseable / ambiguous) / `medium` (non-ISO text) / `low` (ISO text storage notice) |
| **Range & validity** | `RNG_` | D03 Validity / D10 | Date before the plausible floor (`min_date`), after the data extract cut-off (`max_date` / `data_end`), century typos (e.g. off-by-100 years), or sentinel dates (e.g. `1900-01-01`, `1970-01-01`, `9999-12-31`) | `high` |
| **Completeness** | `MIS_` | D04 Completeness | Blank cells, whitespace-only cells, or placeholder tokens (`NA`, `unknown`, `missing`, `-`) in a date column; distinguishes core required dates (`allow_blank: false`) from structurally optional event dates (`allow_blank: true`) | `medium` (required) / `low` (optional) |
| **Dependent completeness** | `DEP_` | D05 Dependent completeness | A paired event/status column is populated without its corresponding date column (e.g. a clinical event recorded without its event date, or an event date recorded without the event status), or a start date without an end date | `medium` / `low` |
| **Within-record order** | `ORD_` | D07 Within-record consistency | Two date columns on the same row violate natural temporal order (`earlier > later`), derived from the dataset's data dictionary and epidemiology (e.g. birth before clinical events, exposure before onset, onset before notification/specimen/admission/outcome, admission before discharge/death, start before end) | `high` |
| **Plausible delay** | `DLY_` | D09 Plausibility / D10 Timeliness | Delay `to - from` exceeds a domain-justified upper bound (`max_days`), separating extreme clinical/operational delays (`plausibility`, D09) from reporting-lag / right-truncation warnings (`timeliness_truncation`, D10) | `medium` / `low` |
| **Batch-entry & calendar heaping** | `HEP_` | D09 Plausibility | Statistical spike where a single calendar day holds abnormally many records relative to its surrounding window (`local_median * ratio_threshold` and `excess >= min_excess`), suggestive of batch-entry date overwriting. Reconnaissance (`date_overview.py`) also checks day-of-month preference (1st / 15th) for long series | `medium` |

## Diagnostic root-cause classes (advisory only)

After evaluating individual flags, `run_date_flags.py` assigns each row a non-destructive `diagnostic_class` based on actionable anomaly flags (excluding pure ISO-text storage notices and structurally allowed blanks):

| `diagnostic_class` | Meaning | How it is determined |
|---|---|---|
| `clean` | No actionable date anomaly flags triggered on this row | `n_anomaly_flags == 0` |
| `swap_consistent` | Two columns (`col_a`, `col_b`) are inverted (`col_a > col_b`), and hypothetically swapping them satisfies **all** `order_rules` on that sheet for that row | Tested strictly in memory; raw values are never swapped |
| `swap_ambiguous` | `col_a > col_b`, but hypothetically swapping them still violates at least one `order_rule` on that row (for example, a compound error combining a swap and a corrupted date) | Requires manual review; never auto-swap |
| `likely_batch_entry_heap` | An `order_rule` involving a date column fails **and** that column falls on a statistically detected heap day (`HEP_*`) | Suggests the date was overwritten by a batch-entry date |
| `on_heap_day_unverified` | No `order_rule` fails, **but** a date column falls on a statistically detected heap day (`HEP_*`) | Alerts reviewers that batch-entry corruption may also affect rows whose chronological order happens to hold |
| `order_conflict_other` | One or more `ORD_*` rules fail without matching a swap or heap hypothesis (for example, when one of the swapped columns is blank) | Requires manual investigation |
| `format_or_range_error` | Unparseable date, ambiguous locale format (`DD/MM` vs `MM/DD`), non-ISO format, or out-of-range / sentinel date without an order conflict | Requires format standardisation or range review |
| `delay_or_completeness_only` | Only `DLY_*`, `DEP_*`, or required-column `MIS_*` flags triggered | Informational / analytical caveat |

## Epidemiologically plausible inversions (do NOT flag as errors)

Not every pair of dates has a strict chronological order. Derive plausible inversions from the current dataset's data dictionary and briefing, and document them under `allowed_inversions` in `date_rules.json` rather than writing `order_rules` for them. Common examples across outbreak datasets:
- **Outcome before notification/reporting**: mild or rapid cases can resolve before surveillance investigation or data entry occurs.
- **Continued exposure/contact after symptom onset**: household or institutional contacts may continue interacting after symptoms begin.
- **Preventive intervention/vaccination after illness onset**: "ever vaccinated before extract" fields include doses administered after an earlier episode.
- **Recent drop in event counts by onset date**: right-truncation caused by reporting lag (D10), not corrupted row dates.

## Privacy constraint (D12)

No file written by this skill may contain personal identifiers (`id`, `name`, or any column marked identifying). Row-level audit tables key every row solely by `excel_row` (1-indexed Excel row number).
