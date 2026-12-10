# Skill Design

Proposed design of the `teamb4-sitrep` skill. Status: **Proposed.** Revise after the no-skill baseline shows what an assistant actually gets wrong. What the skill has to produce is on the [Specification](../SitRep/Specification.md); this page says how the skill folder delivers it.

[[_TOC_]]

> [!NOTE]
> **Version 1 of the skill exists** in `.agents/skills/teamb4-sitrep/` (10 December 2026). It differs from the proposal below in three ways: there is no `prepare_data.py` (de-duplication is inside `compute_indicators.py`); there is a `data_brief.py`, which lists every figure the narrative may cite with its placeholder; and there is no `references/` folder (the writing guidance is in `assets/narrative-template.md`). The skill folder is the authority; this page has not been rewritten to match. Since decisions D12 and D13 the skill also holds a dashboard and four written products, and hands all of them over as tabs of one HTML page: see [Running the Skill](Running-the-Skill.md).
>
> **Changes after the first agent test (`v01`), 10 December 2026:** a `.trend` placeholder that prints the direction with the size ("up 87%"), so the model no longer types "up" or "down"; the build stops with a clear message if the boundary file is not the ward file; the narrative template and the check's failure line say that dates and ages in prose count as typed figures; `SKILL.md` says that "for the Ministry" names the reader, not the issuer, and to use `.venv/bin/python` when a virtual environment was needed. **After `v02`:** a `.days` placeholder that prints the value with its unit ("1 day", "4 days"); `SKILL.md` gives the format of the cut-off date in the file name and says one pass of the final read is enough; list spacing in the page tidied. Across both rounds, flags, existing placeholders, output paths and `compute_indicators.py` are unchanged.

## Design position

**Scripts compute; the model writes.** Every number in the report comes from a bundled script that de-duplicates the line list and calculates the indicators the same way each time. The model's job is to run the scripts, read their output, write the narrative and apply the caveats. A script then assembles the HTML report from the numbers and the narrative.

Reasons:

- The numbers have to be the same on every run. A model re-deriving a de-duplication rule from prose will not do that.
- The mistakes that matter here ([Analytical Pitfalls](../Data/Analytical-Pitfalls.md)) are mistakes of method. Fixing the method in code removes most of them.
- It keeps `SKILL.md` short, which makes it more likely to be followed.

## Proposed folder

```text
.agents/skills/teamb4-sitrep/
  SKILL.md                        instructions (target: under 200 lines)
  scripts/
    prepare_data.py               load workbook, de-duplicate, write clean tables
    compute_indicators.py         all indicators -> indicators.json
    build_report.py               indicators + narrative + ward boundaries -> one HTML file
    check_report.py               verify the finished file against indicators.json
  references/
    indicators.md                 definitions (from the Indicator Catalogue)
    pitfalls.md                   what not to say, and why
    report-structure.md           section-by-section guidance
  assets/
    report-template.html          page skeleton, styles and the small interaction script
    narrative-template.md         the text blocks the model fills in, one per section
```

The `references/` files are the wiki's [Indicator Catalogue](../SitRep/Indicator-Catalogue.md), [Analytical Pitfalls](../Data/Analytical-Pitfalls.md) and [Report Structure](../SitRep/Report-Structure.md), trimmed for a model reader. The wiki stays the place where they are edited and discussed; the skill gets a copy when they change.

## Where it has to run

The skill must work in Claude in VS Code and in the Claude desktop app (decision D8). In VS Code it is read from the repository. In the desktop app's chat it is uploaded as a ZIP of the skill folder and runs in a sandbox with the user's uploaded files. The rules that follow from this are PORT-1 to PORT-7 in the [Specification](../SitRep/Specification.md#where-the-skill-has-to-run). The main ones: one self-contained folder, `SKILL.md` as the file name, only `name` and `description` in the front matter, a description of at most 200 characters, inputs passed as arguments, and no network.

The prototype's scripts in `_prototype/sitrep/` already follow the input and network rules, and are the starting point for the skill's `scripts/` folder.

## Front matter

> [!NOTE]
> This is the early draft, kept for the record. The skill's real front matter is in its `SKILL.md`: name `teamb4-sitrep`, description 193 characters.

```yaml
---
name: sitrep
description: Produce an outbreak Situation Report (SitRep) for decision-makers from
  a line list and supporting surveillance data. Use when asked for a situation
  report, sitrep, outbreak update, epidemiological bulletin or briefing on the
  current state of an outbreak, or to summarise outbreak data for the Ministry
  of Health or an incident manager.
---
```

The description lists the phrases a user might type. It should be tested: if the test harness reports that no skill was triggered for a reasonable prompt, the description is the first thing to fix.

## SKILL.md outline

The sections follow the hackathon's `skill-template`.

| Section | Content |
|---|---|
| **Inputs** | Required: the processed workbook and its sheets; `areas.geojson`. Optional: cut-off date (default: latest date in the data), reporting period length (default 7 days), report number, issue date, review status (default: draft), outputs from other domains. |
| **Tools and resources** | Python with pandas and openpyxl; the bundled scripts; the reference files; the MCP server if configured. No plotting library if charts are written as SVG by the build script (Specification, open decision S1). |
| **Instructions** | The steps below. |
| **Outputs** | The HTML report, the text summary, `indicators.json`, and a short run note listing parameters, rows removed as duplicates and any checks that failed. |
| **Success criteria** | Checks that can be made from the outputs; see [Testing and Evaluation](Testing-and-Evaluation.md#success-criteria). |
| **Limitations and human review** | What the skill does not do, and what a person must check before release. |

## Instruction steps

Draft of the numbered steps, with the reason for each.

1. **Confirm inputs and parameters.** Find the processed workbook. State the cut-off date and reporting period that will be used. *Why: every period figure depends on them, and they must appear in the header.*
2. **Prepare the data** with `prepare_data.py`. Report rows in, records out, duplicates removed. *Why: the line list has near-duplicate rows that exact matching misses.*
3. **Stop if the data looks wrong**: record count far from expected, missing sheets, dates after the cut-off. Tell the user what was found. *Why: a confident report on bad data is worse than none.*
4. **Compute indicators** with `compute_indicators.py`. Do not recalculate any figure by hand. *Why: one source for every number.*
5. **Read `references/pitfalls.md`** before writing. *Why: these are the statements that most often go wrong.*
6. **Write the narrative** in the narrative template, section by section. Refer to figures by placeholder, never by typing them. Highlights last, once the detail is settled. *Why: a typed number can be wrong; a placeholder cannot.*
7. **Add interpretation carefully.** Separate what the data shows from what it may mean. Phrase actions as suggestions for the incident team.
8. **Build the report** with `build_report.py`. It fills in the figures, draws the charts and the ward map with incomplete recent days already marked, and writes one HTML file and the text summary. *Why: consistent charts and layout on every run.*
9. **Check the report** with `check_report.py`: every number traces to `indicators.json`; no names or record identifiers; nothing loaded from outside the file; required caveats present; cut-off stated.
10. **Report back** with where the outputs are, the headline figures, and the list of things a person must review.

## Rules the skill states outright

Short, explicit, and each with its reason, because these are the high-cost errors.

- Never output names or record identifiers. *The data is to be treated as personal data.*
- Never describe incomplete recent onset-date counts as a decline. *Reporting delay.*
- Never compute vaccine effectiveness. *Confounded by time and place.*
- Never give a fatality ratio without its denominator and the outcome-pending caveat.
- Never invent a figure that is not in `indicators.json`. If something is needed and missing, say so.
- Always state the data cut-off on the first page.

## Outputs

| Output | Format | Location (relative to the project root) |
|---|---|---|
| Situation report | One interactive, self-contained HTML file (decision D5) | `outputs/sitrep/sitrep_{cut-off}.html` |
| Text summary | Markdown: highlights and headline table | `outputs/sitrep/sitrep_{cut-off}_summary.md` |
| Narrative as written by the model | Text | `outputs/sitrep/narrative.md` |
| Indicators | JSON | `outputs/sitrep/indicators.json` |
| Run note | Markdown | `outputs/sitrep/run-note.md` |

The test harness requires relative paths only and no references outside the run folder. Scripts take input and output paths as arguments.

Charts and the map are inside the HTML file, so there is no figures folder. Requirements for the file: [Specification](../SitRep/Specification.md).

## Limitations and human review

To be stated in the skill and repeated at the end of every report.

**The skill does not:**

- clean raw data;
- estimate reproduction numbers, projections or vaccine effectiveness;
- verify figures against sources outside the workbook;
- make operational decisions.

**A person must check before release:**

- the headline figures against the indicator file and any previously published totals;
- the trend statement;
- the hospital capacity estimate against bed returns;
- every recommended action;
- that nothing identifies an individual, especially in small wards.

## How the MCP server fits

See [Architecture](../Architecture.md). In short: the skill works from local files with its own scripts. If the MCP server is configured, the skill may fetch pre-computed indicators from it in place of steps 2 and 4. The report and the rules are the same either way.

## Design questions still open

| Question | Options |
|---|---|
| Python or R for the scripts? | Python is assumed here. The harness mentions `setwd()`, so R users are expected too. |
| How are the charts and map drawn in the HTML file? | Specification, open decision S1. The suggested default is that the build script writes SVG directly, which needs no plotting or geospatial library. |
| How are Python dependencies installed in a test run? | A requirements file plus an instruction, or inline script metadata. Needs trying in the baseline. |
| How much of the narrative is templated? | Fixed headings with free text, or fixed sentences with slots. Start with the first; tighten if runs vary too much. Figures are placeholders either way (Specification, NAR-2). |
