# Writing to the project wiki

The project keeps a living wiki in `Documentation/`. Its rules are in `Documentation/Wiki-Guide.md`. These are the ones that apply to the redaction step.

## Where the entry goes

- File: `Documentation/Wiki-Guide.md`, section `## PII redaction log`.
- Each run is a `###` subsection titled with the run name, for example `### 2026-12-10 16:05 UTC: outbreak_data_2026-04-29`. Its content is the run's `_pii_wiki_entry.md`: bullet points, and the table of redacted fields.
- Paste the entry as the **first** subsection of the log, so the newest run is at the top. Do not edit or delete earlier entries.
- One entry per dataset per `redact` run with status `redacted` or `partial`. No entry for `scan`, `verify`, `decrypt`, `unchanged` or `no_pii`.
- **The redacted fields must be listed** in the entry: file, column, what it holds, what it was replaced with, and the cell count.
- Do not change the "Redacting personal data" how-to section unless the procedure itself has changed.
- If the log section is missing, add it at the end of the page with a one-line introduction, then the entry.

## Rules from the Wiki Guide

- **No personal data.** Never paste rows, cell values, names, tokens or record identifiers. A token is linked to a person by anyone who holds the key. Counts, file names and column names are fine.
- **Never paste the key**, its contents or anything derived from it except the key id.
- **Date anything that will go out of date.** The run name carries the run date. Give the data extract date as well.
- **Mark the status of what you write.** Items that need a person are "Open". Leave facts unmarked.
- **Say where numbers come from.** Every entry links the report and names the script that produced it.
- **Decisions and questions have their own pages.** If a person decides something about what counts as personal data (for example, that record identifiers may stay as they are), add it to `Documentation/Project/Decision-Log.md` the same day, and record their decision in `_pii_columns.csv`. If something needs an answer from someone else, add it to `Documentation/Project/Open-Questions.md`.
- **Links** are relative and include `.md`. Use callouts such as `> [!WARNING]` sparingly.

## What not to do

- Do not commit the wiki. The team commits it.
- Do not add pages or `.order` entries for redaction runs. The log lives in one section of one page.
