# Data Management

Domain 1: turning the briefing and the raw workbook into something the other domains can depend on, with a clear record of what was found, what was changed and what could not be resolved. Status: **Proposed.** Two skills are drafted; neither has been through the test harness yet. Written 10 December 2026.

| Page | Use it for |
|---|---|
| [Formal Checks](Data-Management/Formal-Checks.md) | How the Domain 1 skills check their own output files with Z3 before writing the readable version |

> [!NOTE]
> This section describes methods and files only. It quotes no figures from the data, so that a test run that reads the wiki learns nothing about the answers. See [The wiki is visible to test runs](Skill/Testing-and-Evaluation.md#the-wiki-is-visible-to-test-runs).

## Skills

| Skill | What it does | Reads | Changes data? | Status |
|---|---|---|---|---|
| `picot-aims` | Extracts the data pipeline's requirements from the briefing, each with the briefing's words and line numbers, and defines one or more aims in PICOT form (population, intervention, comparison, outcome, time), each linked to columns of the data dictionary | Briefing; the workbook's data dictionary | No | Drafted |
| `dq-dimensions` | Lists every way the data could be wrong, in 12 dimensions, checks each one on every column and sheet, and writes a data-quality profile with the questions a person must settle before cleaning | Raw workbook; briefing; boundary files | No | Drafted |
| Cleaning skill | Applies the fixes decided from the profile, and records every change and every problem left unresolved | Raw workbook; the profile | Yes, into new files only | Planned |

Each skill finds or decides; only the cleaning skill changes anything, and never the source files. As the brief requires, Domain 1 works from the **raw** workbook (see [Hackathon Brief](Project/Hackathon-Brief.md#the-four-domains)).

## Output files

Written relative to the project root, so in a test run they land inside the run folder. Numbered folders keep the order of the pipeline visible (proposal P10 in the [Decision Log](Project/Decision-Log.md)).

| File | Written by | Contents |
|---|---|---|
| `outputs/01_aims/aims.json` | `picot-aims` | The requirements and the aims, in a fixed structure |
| `outputs/01_aims/formalized_aim.md` | `picot-aims` | The same, readable: one PICOT table per aim, the requirements with briefing line numbers, what is out of scope. Written only if the check passes. |
| `outputs/02_quality/dq_checks.json` | `dq-dimensions` | Every check: dimension, columns, rule in words, severity, and the helper that runs it |
| `outputs/02_quality/dq_findings.csv` | `dq-dimensions` | One row per check: problem present or absent, rows affected, percentage, examples without names or identifiers, first Excel rows affected |
| `outputs/02_quality/dq_profile.md` | `dq-dimensions` | The same, readable: a grid of columns against dimensions, every problem found, questions to settle. Written only if the check passes. |
| `*.smt2`, `*z3_report.json` | both | The Z3 formalisation and its result. See [Formal Checks](Data-Management/Formal-Checks.md). |

Other domains can read these files. Whether they will is [open question T10](Project/Open-Questions.md).

## The 12 dimensions

What `dq-dimensions` asks of every column (D02, D03, D04, D09, D12) or every sheet (the rest). A dimension that does not apply has to be marked not applicable, with a reason.

| Code | Dimension | The question |
|---|---|---|
| D01 | Structure | Does the sheet look as the data dictionary says? |
| D02 | Representation | Is the same value always written the same way? |
| D03 | Validity | Is each value allowed? |
| D04 | Completeness | Is the value there? |
| D05 | Dependent completeness | When one field is filled in, is the field that must go with it filled in too? |
| D06 | Uniqueness | Is each record in the data once? |
| D07 | Within-record consistency | Do the fields of one record agree with each other? |
| D08 | Cross-sheet consistency | Do sheets that describe the same things agree? |
| D09 | Plausibility | Is the value possible but unlikely? |
| D10 | Timeliness and truncation | Does the data cover the period it claims to, and how late does it arrive? |
| D11 | Agreement with the briefing | Does the data match the figures the briefing gives? |
| D12 | Personal data | Does the column identify a person? |

## How this relates to other pages

- [Data Quality](Data/Data-Quality.md) records what profiling found and proposes a staged de-duplication rule. `dq-dimensions` flags candidate duplicates but merges nothing; the merging belongs to the cleaning skill. Whether that skill uses the staged rule is [open question T11](Project/Open-Questions.md).
- [Analytical Pitfalls](Data/Analytical-Pitfalls.md) lists mistakes of analysis. The dimensions here are about the data itself; the two lists overlap on duplicates and blanks.
- Names are personal data. Both skills keep names and identifiers out of every output file and out of the chat. The `dq-dimensions` check fails if any finding shows a value from a column that identifies people.

## What the skills need

| Need | For |
|---|---|
| R with `readxl`, `stringdist`, `jsonlite` | Running the data-quality checks |
| Python 3 with `z3-solver`, `openpyxl` | The formal checks |
| No network | Once the packages are installed |
