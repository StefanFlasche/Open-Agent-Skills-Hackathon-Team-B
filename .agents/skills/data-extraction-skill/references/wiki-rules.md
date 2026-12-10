# Writing to the project wiki

The project keeps a living wiki in `Documentation/`. Its rules are in `Documentation/Wiki-Guide.md`. These are the ones that apply to the extraction step.

## Where the entry goes

- File: `Documentation/Wiki-Guide.md`, section `## Data extraction log`.
- Each run is a `###` subsection titled with the run name, for example `### 2026-12-10 15:04 UTC: outbreak_data_2026-04-29.xlsx`. Findings are bullet points under it.
- Paste the run's `_wiki_entry.md` as the **first** subsection of the log, so the newest run is at the top. Do not edit or delete earlier entries.
- One entry per workbook per run. No entry for `unchanged`, `not_a_workbook` or `skipped` files.
- Do not change the "Extracting the raw workbook to CSV" how-to section unless the procedure itself has changed.
- If the log section is missing, add it at the end of the page with a one-line introduction, then the entry.

## Rules from the Wiki Guide

- **No personal data.** The line list, contacts and serosurvey sheets contain names. They are fictional, but the brief says to treat them as real. Never paste rows, cell values, names or record identifiers. Counts, sheet names and column names are fine.
- **Date anything that will go out of date.** The run name carries the run date. Give the data extract date as well.
- **Mark the status of what you write.** Items that need a person are "Open". Leave facts unmarked.
- **Say where numbers come from.** Every entry links the advisory and names the script that produced it.
- **Decisions and questions have their own pages.** If a person decides something about the data in the conversation (for example, that a dropped sheet is expected), add it to `Documentation/Project/Decision-Log.md` the same day. If something needs an answer from someone else, add it to `Documentation/Project/Open-Questions.md`.
- **Links** are relative and include `.md`. Use callouts such as `> [!WARNING]` sparingly.

## What not to do

- Do not commit the wiki. The team commits it.
- Do not add pages or `.order` entries for extraction runs. The log lives in one section of one page.
