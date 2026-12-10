# Date Cleaning Actions and Provenance Policy

This reference defines the dataset-agnostic cleaning actions supported by `dq-date-clean`, the labeled cleaned column convention, and the mandatory audit-trail rules.

## Core principles

1. **Never overwrite raw values.** The raw workbook is untouched. Every audited date column `<col>` is kept verbatim as `<col>__raw` alongside a newly labeled cleaned column **`<col>__clean`** (canonical ISO `YYYY-MM-DD`, or blank `""` when cleared/missing), plus `<col>__clean_action` and `<col>__clean_reason`.
2. **Never invent or impute dates.** A blank or placeholder raw cell always remains blank `""` in `<col>__clean`. Every non-blank value in `<col>__clean` must come deterministically from the row's own raw values (same cell standardized, authorized swap with a partner column on the same row, or explicit locale parse of an ambiguous numeric string).
3. **Document every change and why.** Every semantic cell change (swap, clear, locale disambiguation) produces an entry in `date_change_log.csv` recording `sheet`, `excel_row`, `column`, `old_raw`, `old_iso`, `new_clean`, `action`, `rule_id`, `trigger_flags`, and `reason`. Format standardizations (`excel_date` or `text_non_iso` → `YYYY-MM-DD`) are also recorded per cell in `<col>__clean_action` and summarized in the manifest and report.
4. **Never hide unresolved issues.** Any anomaly not resolved by an approved rule is preserved transparently in `date_unresolved_log.csv` with its `excel_row`, issue class, and reason it was left unresolved.
5. **Zero personal data (D12).** No identifying column (`id`, `name`, or other personal identifier) appears in any output file. Every cleaned table and log keys rows solely by `excel_row` (1-indexed Excel row number).

## Supported cleaning actions

| Action `kind` | What it does to `<col>__clean` | When to use | Logged in `date_change_log.csv`? |
|---|---|---|---|
| `standardize_iso` | Formats unambiguous parsed dates (`excel_date`, `text_iso`, `text_non_iso`) as canonical `YYYY-MM-DD` | Always (for every configured date column) | Format-only changes tracked in `<col>__clean_action` + summary counts; semantic changes logged row-by-row |
| `clear_unparseable` | Sets `<col>__clean = ""` for `unparseable` or `placeholder` cells | Always (invalid calendar dates cannot remain in a cleaned date column) | Yes (`clear_unparseable`) |
| `parse_ambiguous_locale` | Parses `ambiguous_format` (`DD/MM/YYYY` vs `MM/DD/YYYY` where both parts `<= 12`) using an explicitly approved `"dmy"` or `"mdy"` convention; otherwise clears to `""` and marks unresolved | Only when a human reviewer or briefing confirms the source locale | Yes (`parse_ambiguous_locale` or `clear_ambiguous`) |
| `clear_out_of_range` | Sets `<col>__clean = ""` when a date lies outside `[min_date, max_date]` (future dates, sentinel dates like `1900-01-01` or `9999-12-31`, century typos) | When out-of-range dates are confirmed invalid rather than genuine historical dates | Yes (`clear_out_of_range`) |
| `swap_columns` | Writes `(col_b__iso, col_a__iso)` into `(col_a__clean, col_b__clean)` on rows where `col_a > col_b` **and** hypothetically swapping satisfies **all** `order_rules` on that sheet (`require_consistent: true`) | When `dq-date-flags` identifies `swap_consistent` rows and human review approves swapping | Yes — two rows logged (`swap_columns`, one for `col_a`, one for `col_b`) |
| `clear_on_heap_conflict` | Clears `<col>__clean = ""` on rows where `<col>` sits on a statistically detected heap day (`HEP_*`). Supports `scope: "conflict_only"` (default: clears only rows that also violate a linked `order_rule`) or `scope: "all_heap_day"` (clears all rows on that heap day) | When `dq-date-flags` detects batch-entry heaping causing chronological conflicts | Yes (`clear_heap_conflict` or `clear_heap_all`) |
| `resolve_remaining_order_conflict` | Handles rows that still violate an `order_rule` after approved swaps and heap clears (such as `swap_ambiguous` compound errors or `order_conflict_other`). Policies: `"clear_columns"` (clear listed conflicting columns to `""`), `"clear_both"` (clear both columns of every remaining violated order rule to `""`), or `"leave_unresolved"` (keep raw values and record in `date_unresolved_log.csv`) | Always declare explicitly so no residual order conflict is handled silently | Yes if cleared (`clear_order_conflict`); otherwise logged in `date_unresolved_log.csv` |

## Row-level `clean_status` values

| `clean_status` | Meaning |
|---|---|
| `clean_unchanged` | Row had no semantic date errors and satisfies all range and order rules |
| `cleaned_valid` | One or more cleaning actions were applied (`n_semantic_changes > 0`) and the cleaned dates now satisfy **all** range and order rules |
| `cleaned_with_caveat` | All range and order rules hold on cleaned dates, but an informational caveat remains (e.g. `on_heap_day_unverified`, extreme delay `DLY_*`, or paired-date missingness `DEP_*`) |
| `unresolved` | At least one format, range, or chronological order anomaly remains unresolved on the cleaned columns (row is listed in `date_unresolved_log.csv`) |
