# Skill Design

Proposed design of the `sitrep` skill. Status: **Proposed.** Revise after the no-skill baseline shows what an assistant actually gets wrong.

[[_TOC_]]

## Design position

**Scripts compute; the model writes.** Every number in the report comes from a bundled script that de-duplicates the line list and calculates the indicators the same way each time. The model's job is to run the scripts, read their output, write the narrative, apply the caveats and assemble the report.

Reasons:

- The numbers have to be the same on every run. A model re-deriving a de-duplication rule from prose will not do that.
- The mistakes that matter here ([Analytical Pitfalls](../Data/Analytical-Pitfalls.md)) are mistakes of method. Fixing the method in code removes most of them.
- It keeps `SKILL.md` short, which makes it more likely to be followed.

## Proposed folder

```text
.agents/skills/sitrep/
  SKILL.md                        instructions (target: under 200 lines)
  scripts/
    prepare_data.py               load workbook, de-duplicate, write clean tables
    compute_indicators.py         all indicators -> indicators.json
    make_figures.py               epidemic curve, age chart, ward map
    check_report.py               verify the finished report against indicators.json
  references/
    indicators.md                 definitions (from the Indicator Catalogue)
    pitfalls.md                   what not to say, and why
    report-structure.md           section-by-section guidance
  assets/
    sitrep-template.md            report skeleton with placeholders
```

The `references/` files are the wiki's [Indicator Catalogue](../SitRep/Indicator-Catalogue.md), [Analytical Pitfalls](../Data/Analytical-Pitfalls.md) and [Report Structure](../SitRep/Report-Structure.md), trimmed for a model reader. The wiki stays the place where they are edited and discussed; the skill gets a copy when they change.

## Front matter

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
| **Inputs** | Required: the processed workbook and its sheets; `areas.geojson`. Optional: cut-off date (default: latest date in the data), reporting period length (default 7 days), output format, outputs from other domains. |
| **Tools and resources** | Python with pandas and openpyxl; a plotting library; the bundled scripts; the reference files; the MCP server if configured. |
| **Instructions** | The steps below. |
| **Outputs** | The report file, the figures, `indicators.json`, and a short run note listing parameters, rows removed as duplicates and any checks that failed. |
| **Success criteria** | Checks that can be made from the outputs; see [Testing and Evaluation](Testing-and-Evaluation.md#success-criteria). |
| **Limitations and human review** | What the skill does not do, and what a person must check before release. |

## Instruction steps

Draft of the numbered steps, with the reason for each.

1. **Confirm inputs and parameters.** Find the processed workbook. State the cut-off date and reporting period that will be used. *Why: every period figure depends on them, and they must appear in the header.*
2. **Prepare the data** with `prepare_data.py`. Report rows in, records out, duplicates removed. *Why: the line list has near-duplicate rows that exact matching misses.*
3. **Stop if the data looks wrong**: record count far from expected, missing sheets, dates after the cut-off. Tell the user what was found. *Why: a confident report on bad data is worse than none.*
4. **Compute indicators** with `compute_indicators.py`. Do not recalculate any figure by hand. *Why: one source for every number.*
5. **Make the figures** with `make_figures.py`. *Why: consistent charts, with incomplete recent days already marked.*
6. **Read `references/pitfalls.md`** before writing. *Why: these are the statements that most often go wrong.*
7. **Write the report** from the template, section by section, using only values from `indicators.json`. Highlights last, once the detail is settled.
8. **Add interpretation carefully.** Separate what the data shows from what it may mean. Phrase actions as suggestions for the incident team.
9. **Check the report** with `check_report.py`: every number traces to `indicators.json`; no names or record identifiers; required caveats present; cut-off stated.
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
| Situation report | Markdown first; other formats to be decided | `outputs/sitrep/sitrep_{cut-off}.md` |
| Figures | PNG | `outputs/sitrep/figures/` |
| Indicators | JSON | `outputs/sitrep/indicators.json` |
| Run note | Markdown | `outputs/sitrep/run-note.md` |

The test harness requires relative paths only and no references outside the run folder. Scripts take input and output paths as arguments.

Output format is an [open question](../Project/Open-Questions.md) (T1).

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
| Which plotting library, and does the map need a geospatial dependency? | Plain matplotlib can draw GeoJSON polygons without geopandas. Fewer dependencies is safer in a clean checkout. |
| How are Python dependencies installed in a test run? | A requirements file plus an instruction, or inline script metadata. Needs trying in the baseline. |
| How much of the narrative is templated? | Fixed headings with free text, or fixed sentences with slots. Start with the first; tighten if runs vary too much. |
