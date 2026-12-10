# Wiki Guide

How to view, edit and extend this wiki.

## Viewing

From the `Documentation` folder of the hackathon repository:

```bash
npm run setup   # once
npm run wiki    # http://localhost:4400
```

To use another port: `node _viewer/server.mjs --port 4500`.

The viewer gives you a sidebar, search (press `/`), an "On this page" list, and live reload when a file is saved. It only listens on your own machine.

The pages are plain markdown. They also render in VS Code preview and on any git host, so the viewer is a convenience and not a requirement.

## Conventions

The wiki follows Azure DevOps wiki conventions so it can be published there (or anywhere else) without rework.

| Convention | Rule |
|---|---|
| File names | Words joined by hyphens: `Data-Quality.md` shows as "Data Quality". |
| Sub-pages | A page `Data.md` plus a folder `Data/` makes "Data" a parent page. Sub-pages go in the folder. |
| Page order | Each folder has a `.order` file listing page names (no `.md`), one per line. Pages not listed appear after the listed ones, alphabetically. |
| Links | Relative markdown links including `.md`, for example `[Line List](Data/Line-List.md)`. |
| Images | Put files in `.attachments/` and link with a path from the page, for example `![curve](../.attachments/epi-curve.png)`. |
| Diagrams | Mermaid, in the Azure DevOps form: a line `::: mermaid`, the diagram, then a line `:::`. The viewer also accepts fenced `mermaid` code blocks. |
| Contents list | A line containing only `[[_TOC_]]` inserts the page's headings. |
| Callouts | `> [!NOTE]`, `> [!TIP]`, `> [!IMPORTANT]`, `> [!WARNING]`, `> [!CAUTION]` at the start of a quote block. |

Folders starting with `_` or `.` are not treated as pages.

## Adding a page

1. Create the markdown file in the right folder, named with hyphens.
2. Add its name to that folder's `.order` file where you want it to appear.
3. Link to it from the parent page.

Links to pages that do not exist yet are shown in red with a dotted underline, so missing pages are easy to spot.

## Keeping it living

- **Change the page when the fact changes.** If a decision is made in conversation, put it in the [Decision Log](Project/Decision-Log.md) the same day.
- **Mark the status of what you write.** Use "Decided", "Proposed" or "Open" so readers know how much weight to put on it.
- **Move answered questions.** When an [Open Question](Project/Open-Questions.md) is settled, record the answer in the Decision Log and remove the question.
- **Date anything that will age.** Figures carry the date of the data extract; plans carry the date they were written.
- **Say where numbers come from.** Data figures should be reproducible with `_tools/profile_data.py` (see below) or state how they were calculated.

## Regenerating the data figures

Every number in the [Data](Data.md) section comes from one script:

```bash
python3 -I _tools/profile_data.py ../data-scenario-B > _tools/profile_output.txt
```

Run it from the `Documentation` folder. It needs `pandas` and `openpyxl`. It reads the workbooks and writes nothing to the data folder. The saved output, `_tools/profile_output.txt`, is the reference for the figures quoted in the wiki. It contains no names or record identifiers.

If the data changes, rerun the script, compare the output with the saved copy, and update the pages that quote the changed figures.

## Extracting the raw workbook to CSV

Status: **Decided**, 10 December 2026 (D5 to D8 in the [Decision Log](Project/Decision-Log.md)).

The `data-extraction-skill` in `.agents/skills/` is the first step of the data pipeline. Ask the assistant, for example, "Extract the raw workbook in data-scenario-B/raw to CSV". It:

- identifies each file from its contents, not its extension, and flags damaged or password-protected files, web pages saved as `.xls`, and Excel lock files;
- writes every sheet of a workbook to `extracted_files/<file name>/<sheet name>.csv` in the workbook's folder, with values exactly as stored (no cleaning);
- compares the run with the previous extraction of the same file, or of the previous dated extract, and reports sheets, columns and rows that were added or dropped;
- never stops on a bad sheet: it extracts what it can and lists what needs a person in `_extraction_advisory.md`, next to the CSVs;
- adds a line to `extracted_files/_extraction_log.csv` and an entry to the [Data extraction log](#data-extraction-log) at the end of this page.

The skill is language-agnostic. The assistant writes the script in R or Python from the skill's specification (`references/extraction-spec.md`) and saves it as `scripts/extract_workbook.R` or `scripts/extract_workbook.py` in the project root. `scripts/` is git-ignored, so the script is not committed. To rerun without an assistant, from the project root:

```bash
Rscript scripts/extract_workbook.R data-scenario-B/raw
python3 scripts/extract_workbook.py data-scenario-B/raw
```

> [!IMPORTANT]
> Read the advisory before using the CSVs. A dropped sheet or column, a falling row count or a hidden sheet needs a decision. Record it in the [Decision Log](Project/Decision-Log.md).

## Creating and maintaining column mapping configs

Status: **Proposed**, 10 December 2026.

The `data-mapping-configs` skill in `.agents/skills/` is the second step of the Domain 1 data pipeline. Ask the assistant, for example, "Create column mapping configs for the extracted CSVs in `data-scenario-B/raw/extracted_files/outbreak_data_2026-04-29`". It:

- inspects each extracted CSV (and any accompanying `data_dictionary.csv`) without outputting personal data;
- normalises column names to lowercase `snake_case` (for example `fname` → `first_name`, `dname` → `district_name`) and writes one JSON (or YAML, when `PyYAML` is installed) config per dataset into `file_mappings/` at the project root;
- always stops to ask a person to decide on any ambiguity — ambiguous abbreviations, generic headers (`id`, `date`, `from`, `to`), context-dependent columns, metadata sheets, target collisions, or schema drift — and stores every decision in the config;
- suggests required reference datasets based on observations in the extracted CSVs, distinguishing files already in the workspace (such as `facilities.csv`, `population.csv`, `mobility.csv`, `areas.geojson`, `health_zones.geojson`) from missing recommended code lists or alias tables, and consolidates them in `file_mappings/_reference_datasets.json`;
- adds a concise entry to the [Data mapping log](#data-mapping-log) at the end of this page.

The skill bundles a standard-library Python 3 CLI at `.agents/skills/data-mapping-configs/scripts/manage_mappings.py` for inspecting CSVs and creating, editing, diffing, and validating configs without an assistant. From the project root:

```bash
# Inspect extracted CSVs for ambiguities and suggested reference datasets
python3 .agents/skills/data-mapping-configs/scripts/manage_mappings.py inspect data-scenario-B/raw/extracted_files/outbreak_data_2026-04-29

# Create a new config (from CSV, CLI flags, or --interactive)
python3 .agents/skills/data-mapping-configs/scripts/manage_mappings.py create --from-csv data-scenario-B/raw/extracted_files/outbreak_data_2026-04-29/linelist.csv --output-dir file_mappings

# Edit an existing config (CLI flags or --interactive)
python3 .agents/skills/data-mapping-configs/scripts/manage_mappings.py edit file_mappings/linelist.json --interactive

# Check for schema drift and validate all configs
python3 .agents/skills/data-mapping-configs/scripts/manage_mappings.py validate file_mappings --check-sources --strict
```

> [!IMPORTANT]
> Resolve every `needs_review` column with a person before using `file_mappings/` downstream, and record cross-dataset naming or reference-data decisions in the [Decision Log](Project/Decision-Log.md).

## No personal data in the wiki

The line list, contacts and serosurvey sheets contain names. They are fictional, but the brief says to treat them as real personal data. Do not paste rows, names or record identifiers into wiki pages. Aggregated counts are fine.

## Data extraction log

One subsection per extraction run, newest first, written by the `data-extraction-skill`. Each entry gives the run's status, what changed since the previous run, and what needs a person, as counts and names of sheets and columns only. The detail is in the advisory each entry links to.

### 2026-12-10 14:32 UTC: outbreak_data_2026-04-29.xlsx

- **Status:** Complete. 9 of 9 sheets extracted, 63,791 data rows. Data extract date: 29 April 2026.
- **Compared with:** no previous run (first run).
- **Changes:** none (first run).
- **Needs attention:** nothing.
- **Notes:** dates stored as text in 7 column(s) of `linelist`; numbers stored as text in 2 column(s) of `linelist`, 2 column(s) of `facilities`; text with leading or trailing spaces in 5 column(s) of `linelist`. See the advisory's column notes.
- **Advisory:** `data-scenario-B/raw/extracted_files/outbreak_data_2026-04-29/_extraction_advisory.md`. Script: `scripts/extract_workbook.R` (R).

## Data mapping log

One subsection per mapping run, newest first, written by the `data-mapping-configs` skill. Each entry lists the source folder, configs created or updated in `file_mappings/`, ambiguity decisions recorded, reference dataset counts, and any open `needs_review` items — as counts and names of datasets and columns only (no personal data).

