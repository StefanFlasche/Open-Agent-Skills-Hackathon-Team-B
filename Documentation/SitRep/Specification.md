# Specification

What the `teamb4-sitrep` skill has to produce, written as numbered requirements the team can accept, change or strike out. Status: **Draft 0.2, 10 December 2026, for team review.** A throwaway prototype has been built to test the design; its results are under [Prototype findings](#prototype-findings). The skill itself is not built.

The team's stated preference (decision D5) is that the skill generates **one interactive, self-contained HTML file**. Everything else on this page is a proposal built around that.

[[_TOC_]]

## Summary

| Question | Answer in this draft |
|---|---|
| What comes out? | One HTML file per report, for one data cut-off. It opens in any browser by double-clicking, with no server and no internet. |
| What is in it? | The sections on [Report Structure](Report-Structure.md), with the indicators in the [Indicator Catalogue](Indicator-Catalogue.md). |
| What is interactive? | Charts with exact values on hover, a choice of onset or reporting date for the epidemic curve, a ward map linked to a sortable ward table, and the definition and caveat behind every figure. |
| Who computes the numbers? | Scripts. The model writes the narrative and never types a figure. |
| What else comes out? | The indicators as a data file, and a short text summary. See [Other outputs](#other-outputs). |
| What is it not? | A live dashboard. It is a snapshot: the data is fixed when the file is built. |

## How the report is produced

::: mermaid
graph TD
  W[Processed workbook] --> P[Prepare data: de-duplicate]
  P --> C[Compute indicators]
  C --> I[(Indicators file)]
  X[Other domains' outputs, optional] -.-> I
  M[MCP server, optional] -.-> I
  I --> N[Model writes narrative with placeholders]
  G[Ward boundaries] --> B[Build report]
  I --> B
  N --> B
  B --> H[sitrep.html]
  B --> S[Text summary]
  H --> K[Check report]
  I --> K
:::

The **indicators file** is the seam. Everything above it in the diagram computes numbers; everything below it presents them. The report builder reads only the indicators file, the narrative and the ward boundaries. It never opens the workbook.

This matters because we have not decided whether our skill computes every indicator itself or takes some from the Domain 2 and 3 skills (open question T3). With this seam, that decision does not change the report builder.

## Requirements

Priority: **Must** is needed for a first usable version. **Should** is expected in the version we submit. **Could** is worth doing if time allows.

### Output file

| ID | Requirement | Priority |
|---|---|---|
| OUT-1 | The report is a single `.html` file. Styles, scripts, data, charts and map are all inside it. | Must |
| OUT-2 | It opens by double-clicking, from a local disk or an email attachment, with the network switched off. | Must |
| OUT-3 | It loads nothing from outside itself: no web fonts, no script or style links, no remote images, no calls to any server. | Must |
| OUT-4 | The file declares a content security policy that blocks all external loading, so the browser enforces OUT-3. Confirmed in Chrome with the prototype. | Should |
| OUT-5 | File name: `sitrep_{cut-off date}.html`, for example `sitrep_2026-04-28.html`, written to `outputs/sitrep/`. | Must |
| OUT-6 | File size stays under 500 KB. The prototype's full report is 179 KB. | Should |
| OUT-7 | It works in current versions of Chrome, Edge, Firefox and Safari, and is readable on a phone. | Should |
| OUT-8 | The same inputs give the same file. The issue date and report number are parameters, not read from the clock. | Should |

### Content

| ID | Requirement | Priority |
|---|---|---|
| CON-1 | The report has the sections on [Report Structure](Report-Structure.md), in that order. | Must |
| CON-2 | The first screen, and the first printed page, hold the header, highlights and headline figures, and make sense alone. | Must |
| CON-3 | The data cut-off, the reporting period and the comparison period are stated in the header. | Must |
| CON-4 | A status line says the report is a draft generated with AI assistance. The status is a build parameter that defaults to draft; a person changes it by rebuilding after review, because a finished file cannot change itself. | Must |
| CON-5 | Every figure shows its period, and its denominator where it has one. | Must |
| CON-6 | Incomplete recent data is marked on the chart itself (shaded and labelled), not only in the text. | Must |
| CON-7 | Each section separates what the data shows from what it may mean. | Should |
| CON-8 | The report ends with data notes, limitations and a list of what a person must check before release. | Must |
| CON-9 | A footer records the source file name, the extract date, the number of duplicate rows removed, the skill version and the build parameters. | Should |

### Interaction

| ID | Requirement | Priority |
|---|---|---|
| INT-1 | A section menu stays in view, and each section has its own link (for example `#place`). | Must |
| INT-2 | Hovering over or tapping any chart mark shows its exact value, date or category, and denominator. | Must |
| INT-3 | The epidemic curve of confirmed cases can be switched between date of onset and date of reporting, and between daily and weekly. The incomplete period stays marked in every view. | Must |
| INT-3a | Validated alerts per day are a separate chart with its own title and scale, not a third view of the curve. Alerts include illnesses later ruled out, so they are a different measure from confirmed cases. | Must |
| INT-4 | The ward map can be switched between measures: cumulative rate, cases this period, vaccine coverage, investigation rate. | Must |
| INT-5 | The ward table sorts by any column and filters by health zone. | Must |
| INT-6 | Selecting a ward on the map highlights its row in the table, and the other way round. | Should |
| INT-7 | Every headline figure and table heading can be opened to show its definition, formula and caveat, taken from the Indicator Catalogue. | Should |
| INT-8 | A health zone selector shows headline figures and charts for one zone. This gives the "Zone SitRep" variant from the same file. | Could |
| INT-9 | Selecting a ward opens a small panel with that ward's own curve and figures. | Could |
| INT-10 | A button prints the report or saves it as PDF. | Should |
| INT-11 | The ward table can be downloaded as CSV. It holds the same aggregates as the table and nothing more. | Could |

Not planned: free-text questions, uploading new data into the report, any call to a server, live refresh.

### Reading without scripts, and on paper

Scripts are often blocked in email previews and document stores, and SitReps are still printed for meetings. The report has to survive both.

| ID | Requirement | Priority |
|---|---|---|
| DEG-1 | With scripts blocked, every section, every table and the default view of every chart and the map are still visible. Only the controls are lost. | Must |
| DEG-2 | Printing gives a clean A4 document: controls hidden, default views shown, first page as in CON-2, ward table after the map, no chart split across pages. | Must |
| DEG-3 | Every chart has its numbers available as a table, collapsed by default. | Should |
| DEG-4 | Colour is never the only carrier of meaning. The palette is distinguishable with colour vision deficiency and has adequate contrast. | Should |
| DEG-5 | All controls work from the keyboard, and the page uses proper headings. | Should |

DEG-1 points to a design: **charts are drawn into the file when it is built, and the script only switches between them and adds tooltips.** See [Open decisions](#open-decisions), S1.

### Data contract

| ID | Requirement | Priority |
|---|---|---|
| DAT-1 | All numbers reach the report through one indicators file, `indicators.json`. | Must |
| DAT-2 | The report builder does not read the workbook. | Must |
| DAT-3 | The file carries a schema version, the source file name, cut-off, both periods, rows read and records after de-duplication. | Must |
| DAT-4 | Each indicator has an ID from the Indicator Catalogue, a value, a period with its date basis, the previous period's value where there is one, a numerator and denominator where relevant, its definition and caveats, and a flag for provisional data. | Must |
| DAT-5 | Series (per day, per week), and tables by ward, health zone and age group, are in the same file. | Must |
| DAT-6 | Estimates from other domains (reproduction number, projections) go in a separate, optional block with their source and date. If the block is empty, the report says no model estimates were available. | Should |
| DAT-7 | The builder refuses to run, with a clear message, if a required indicator is missing or the schema version is not one it knows. | Should |
| DAT-8 | Each indicator has the same fields as the response already proposed for the [MCP server](../Architecture/MCP-Server.md), so one shape serves both. | Should |

Sketch of the file, to be fixed when the indicator script is written:

```json
{
  "meta": {
    "schema_version": "0.1",
    "source_file": "outbreak_data_processed_2026-04-29.xlsx",
    "cut_off": "2026-04-28",
    "period": {"from": "2026-04-22", "to": "2026-04-28"},
    "previous_period": {"from": "2026-04-15", "to": "2026-04-21"},
    "rows_read": 52957,
    "records_after_deduplication": 51672
  },
  "indicators": {
    "C2": {
      "name": "Confirmed cases, period",
      "value": 4376,
      "previous": 2338,
      "change_pct": 87.2,
      "period": {"from": "2026-04-22", "to": "2026-04-28", "date_basis": "reporting"},
      "definition": "Records with case_type = Confirmed case and date_reporting in the period",
      "caveats": ["494 confirmed cases have no reporting date and are not counted in any period"],
      "provisional": false
    }
  },
  "series": {"confirmed_by_reporting_date_daily": [{"date": "2026-04-28", "value": 0, "provisional": true}]},
  "by_ward": [],
  "by_zone": [],
  "by_age_group": [],
  "external_estimates": []
}
```

The values in the `series` line are placeholders to show the shape, not data.

### Narrative and numbers

| ID | Requirement | Priority |
|---|---|---|
| NAR-1 | The model writes the narrative as text blocks, one per section, in a separate file. | Must |
| NAR-2 | The model does not type figures. It writes placeholders that name an indicator, and the builder fills them in and formats them. | Must, if open decision S2 confirms it |
| NAR-3 | The check flags any number in the narrative that did not come from a placeholder. | Should |
| NAR-4 | Narrative length is capped per section: highlights four to six bullets, other sections about 80 words. | Should |
| NAR-5 | Recommended actions are phrased as suggestions for the incident team to consider. | Must |
| NAR-6 | The rules in [Skill Design](../Skill/Skill-Design.md#rules-the-skill-states-outright) apply to every block: no decline claimed from recent onset dates, no vaccine effectiveness, no unqualified fatality ratio. | Must |

Example of a narrative line as the model would write it. The placeholder syntax is illustrative:

```text
{{C2}} confirmed cases were reported in {{period.label}}, against {{C2.previous}} in the period before.
```

NAR-2 is stricter than the earlier design, where the model typed numbers and a script checked them afterwards. It is proposed because it makes a wrong number impossible, not just detectable. It needs trying in the first skill version: if models handle placeholders badly, fall back to typed numbers plus the check.

### Privacy

A self-contained file carries its data with it. Whatever is embedded goes to every reader, and to anyone they forward it to.

| ID | Requirement | Priority |
|---|---|---|
| PRV-1 | The file contains aggregates only. No names, no record identifiers, no row-level data, visible or hidden. | Must |
| PRV-2 | Nothing is embedded that the report does not show. | Must |
| PRV-3 | The finest breakdowns are: ward by day for case counts; ward, cumulative, for admissions and deaths; city-wide for age by sex. No ward by age tables. | Should |
| PRV-4 | Small-number rule for cross-tabulations: to be decided. See open decision S4. | To decide |
| PRV-5 | The check searches the finished file's source for every name and identifier in the workbook, and fails if any is found. | Must |

### Build and dependencies

| ID | Requirement | Priority |
|---|---|---|
| BLD-1 | The report is built by a script in the skill folder, from the indicators file, the narrative file and `areas.geojson`. | Must |
| BLD-2 | Nothing needs installing beyond what the indicator scripts already need (Python with pandas and openpyxl). No Node, no build step, no browser. | Must |
| BLD-3 | Building needs no network. | Must |
| BLD-4 | The page template, styles and script are plain, readable files in the skill's `assets/` folder, so a reviewer can inspect them. Nothing minified that we did not write. | Should |
| BLD-5 | All paths are relative and passed as arguments, as the test harness requires. | Must |
| BLD-6 | The ward map is drawn from `areas.geojson` at build time. The coordinates are fictional, so there is no base map. | Must |

### Where the skill has to run

The team requires the skill to work in Claude in VS Code and in the Claude desktop app (decision D8). The two load skills differently, so the skill has to be written for the stricter of each rule. What the documentation says, read on 10 December 2026. The pages describe custom skills uploaded to Claude (claude.ai); they do not mention the desktop app's chat by name, so the right-hand column is our reading of how it applies there. **None of it has been tried in the desktop app yet**:

| | Claude Code (VS Code, terminal, the desktop app's Code tab) | Claude desktop chat (inferred from the claude.ai documentation) |
|---|---|---|
| How the skill gets there | Read from the project: `.claude/skills/{name}/SKILL.md`, which links to `.agents/skills/` | Uploaded by each user as a ZIP of the skill folder, in the app's skills settings. Code execution must be switched on. |
| Where it runs | On the user's computer, in the repository | In a sandbox, with the user's files uploaded to the conversation |
| Network and packages | The computer's own | May have no network, depending on settings |
| Kept in step | By git | Not at all. A changed skill has to be zipped and uploaded again. |

| ID | Requirement | Priority |
|---|---|---|
| PORT-1 | The skill works in Claude in VS Code and in the Claude desktop app. | Must |
| PORT-2 | The skill is one folder with `SKILL.md` at its top and everything it needs inside it. The same folder, zipped, is what gets uploaded to the desktop app. | Must |
| PORT-3 | The front matter has only `name` and `description`. The name uses lowercase letters, numbers and hyphens, is at most 64 characters, matches the folder name, and does not contain "claude" or "anthropic". The description is at most 200 characters. (The developer documentation allows 1,024; the Help Center says 200, so we use 200. The Help Center also writes the file name in lowercase, `skill.md`; the developer documentation and the hackathon use `SKILL.md`, which we keep.) | Must |
| PORT-4 | Scripts are given their inputs as arguments and assume nothing about folder layout. The workbook may be in the repository or uploaded to a chat. | Must |
| PORT-5 | No step needs the network. Nothing is installed beyond pandas and openpyxl (plus matplotlib for the figures of the Markdown products, D12), and the skill says what to do if they are missing. | Must |
| PORT-6 | The ward map is optional. If no boundary file is supplied, the report is built without the map and says so. | Should |
| PORT-7 | The MCP server stays optional (proposal P8). An uploaded skill may have no network access. | Must |

## Layout sketch

A wireframe of the first screen and what follows. The figures are from the [Epi Snapshot](../Data/Epi-Snapshot.md).

```text
+--------------------------------------------------------------------------------+
| Pandemic influenza A(H5N12), Kirmi City: Situation Report No. N                |
| Data to 28 April 2026 | Period 22-28 April vs 15-21 April | DRAFT FOR REVIEW   |
|                                           [ All zones v ]  [ Print / PDF ]     |
+--------------------------------------------------------------------------------+
| HIGHLIGHTS                           | HEADLINE FIGURES                        |
| - The outbreak is growing quickly    |             Total   Period   Previous   |
| - Where it is worst                  | Confirmed   8,640   4,376    2,338  up  |
| - Who is most affected               | Deaths        120      69       30  up  |
| - Hospital pressure                  | Admissions  1,474     617      461  up  |
| - State of the response              | Doses     154,440  ...                  |
| - The main caveat                    | (each figure opens its definition)      |
+--------------------------------------------------------------------------------+
| Time | Place | Person | Severity | Surveillance | Vaccination | Contacts | ... |
+--------------------------------------------------------------------------------+
| EPIDEMIC CURVE, confirmed cases    (o) onset  ( ) reporting  [ daily | weekly ]|
|                                              ::::::::                          |
|                         #  # ## ### #### ####::##:#::                          |
|        .  . # # ## ## ### ##################::##:##:  <- shaded: incomplete    |
| What the data shows ...                 What it may mean ...                   |
| VALIDATED ALERTS PER DAY (separate chart: the timeliest signal)                |
+--------------------------------------------------------------------------------+
| WARD MAP  [ rate per 100,000 v ]     | WARD TABLE  [ zone v ]  sortable        |
|   (select a ward: row is highlighted)| Ward  Zone  Pop  Confirmed  Rate  ...   |
+--------------------------------------------------------------------------------+
| ... person, severity, surveillance, vaccination, contacts, outlook ...         |
+--------------------------------------------------------------------------------+
| GAPS AND SUGGESTED ACTIONS | DATA NOTES | REVIEW CHECKLIST | DEFINITIONS       |
+--------------------------------------------------------------------------------+
```

## Other outputs

The team asked for other suggestions. Three, all from the same indicators file, none needing extra tools:

| Output | What it is | Why |
|---|---|---|
| Print and PDF | The same HTML file, printed from the browser (DEG-2). | Meetings and formal circulation still run on paper and PDF. It costs a print stylesheet, not a second generator. |
| Text summary | `sitrep_{cut-off}_summary.md`: the highlights and the headline table. | It can be pasted into an email or chat above the attachment, and it is easy to compare between test runs. |
| Indicators file | `indicators.json`, kept alongside the report. | Other teams' skills, the MCP server and the next SitRep can reuse the numbers. It is also what the check runs against. |

Considered and not proposed:

| Format | Why not, for now |
|---|---|
| Word or PowerPoint | Needs extra libraries, is not interactive, and the styling is hard to control from a script. Worth revisiting if the Ministry's process needs an editable document. |
| PDF generated directly | Needs a rendering tool in the run environment. Browser printing gives the same result. |
| Live dashboard | Needs hosting and a data service, and shows whatever is current, not a dated, reviewed statement. |
| Notebook or Quarto report | Adds a toolchain that a clean checkout may not have. |

## Acceptance checks

These extend the success criteria on [Testing and Evaluation](../Skill/Testing-and-Evaluation.md#success-criteria), which cover whether the content is right. The checks below cover whether the file is right.

| # | Check | How | Covers |
|---|---|---|---|
| A1 | One file, under the size limit | List the output folder | OUT-1, OUT-6 |
| A2 | Nothing loaded from outside | Search the source for external addresses in scripts, styles, images and fonts, and for network calls in the script | OUT-3 |
| A3 | Opens offline with no errors | Open it in a real browser with the network off; no errors in the console, no requests | OUT-2, OUT-7 |
| A4 | Readable with scripts blocked | Open it with scripts disabled; every section, table and default chart is there | DEG-1 |
| A5 | Prints cleanly | Print preview; first page is header, highlights, headline figures | DEG-2, CON-2 |
| A6 | Numbers match the indicators file | Script compares every figure in the file with `indicators.json` | DAT-1, NAR-2 |
| A7 | No personal data | Script searches the source for all names and identifiers in the workbook | PRV-1, PRV-5 |
| A8 | Interactions work | Try each control once: onset or reporting date, daily and weekly, map measure, table sort, zone filter, definitions | INT-1 to INT-7 |
| A9 | Incomplete data is marked in every view | Switch through every curve view | CON-6, INT-3 |
| A10 | Same inputs, same file | Build twice and compare | OUT-8 |

A2, A6, A7 and A10 can run inside the skill as `check_report.py`. A3, A4, A5, A8 and A9 need a person or a browser, and belong in the review checklist until we know whether a browser is available in test runs.

## Open decisions

For the team. Each has a suggested default so work is not blocked.

| # | Decision | Options | Suggested default |
|---|---|---|---|
| S1 | How are the charts drawn? Prototype result: (a) works. | (a) The build script writes the charts into the file as SVG; the page script only switches views and shows tooltips. (b) The page script draws charts from embedded data, with hand-written code. (c) A third-party chart library is copied into the file. | (a). It meets DEG-1 with no extra work, needs no browser to check, and keeps third-party code out of the pull request. The cost is that rich interactions such as zooming are harder. Option (c) gives the richest charts but puts a large file we did not write into the skill. |
| S2 | Does the narrative use placeholders for numbers (NAR-2)? | Placeholders, or typed numbers checked afterwards | Placeholders, tested in v01 |
| S3 | What format is the narrative file? | Plain text with a heading per section, or JSON | Plain text with headings; easier for a model to write well |
| S4 | Is small-number suppression needed, and at what threshold? | None; suppress counts under 5 in cross-tabulations; coarser breakdowns only | Coarser breakdowns only (PRV-3). Ask the organisers whether suppression is expected with fictional data |
| S5 | Does the baseline prompt name the format? | Keep the prompt format-free, or add "as an HTML file" to the baseline and every test | Keep it format-free. A real user would not specify, and choosing a good format is part of what the skill adds. The content criteria still compare. |
| S6 | One language, or more? | English only; or labels held separately so a second language can be added | English only, with labels kept in one place |
| S7 | Light and dark display? | Light only; or follow the reader's setting | Light only. Print is light, and one palette is easier to get right |

## Prototype findings

A throwaway prototype was built on 10 December 2026 in `Documentation/_prototype/sitrep/`, outside `.agents/skills/`. It uses the real data and builds the whole report. Open `_prototype/sitrep/out/sitrep_2026-04-28.html` to see it; the folder's README says how to rebuild it.

> [!WARNING]
> The prototype makes the problem on [Testing and Evaluation](../Skill/Testing-and-Evaluation.md#the-wiki-is-visible-to-test-runs) worse. Once committed, a test run can find a working generator and a finished report in the repository. Settle open question T9 before running the baseline.

### What was measured

| Question | Result |
|---|---|
| S1: can the build script draw the charts, with the page script only switching views? | Yes. Four views of the epidemic curve, the alerts chart and a ward map with four measures are all in the file as SVG. The builder uses the Python standard library only. |
| OUT-6: file size | 179 KB for the whole report, against a first guess of 2 MB. The limit can come down to 500 KB. |
| OUT-4: content security policy | Works for a file opened from disk in Chrome. An external image and a network call added as a test were both blocked, and the page's own styles and script ran. |
| OUT-8: same inputs, same file | Two builds were identical byte for byte. This was compared by hand; it is not yet part of the check script. |
| DEG-1: scripts blocked | With the script removed, every section and the default charts are shown and the controls are hidden. Checked by screenshot for the first three sections. |
| DEG-2: print | Chrome's print to PDF gives 9 A4 pages. Page 1 is the header, highlights and headline figures. Only page 1 was inspected. |
| Interactions | Switching curve views, map measure, table sort, zone filter, ward-to-row link and tooltips all worked when driven by a test script in headless Chrome. One line was added to the page script afterwards (charts open at the latest dates on narrow screens); the final file was re-checked only for the script running to the end without error. |
| A6: figures match the indicators file | 425 tagged figures checked: the narrative, headline table, ward, zone and age tables. A deliberately altered figure was caught. Not covered: the alert funnel and positivity tables, the "show the numbers" tables, tooltips, labels on the bars, and the text summary. The check uses the builder's own number formatting, so it would not catch a formatting error. |
| NAR-3: typed figures | 90 placeholders in the sample narrative, no typed figures. Figures typed in as a test were caught. |
| A2: nothing loaded from outside | Clean. An external image added as a test was caught. |
| A7: names | 56,909 names from both workbooks searched in the report and the indicators file. None found. Record identifiers are not searched for, because they are short numbers that would match ordinary figures. The text summary is not searched. |
| Indicators | All 44 values compared with the [Indicator Catalogue](Indicator-Catalogue.md) reference values matched. One value outside those 44 differed: onset-date completeness is 94.7%, and the catalogue said 94.6% through a rounding slip, now corrected. |
| Speed | Indicators about 10 seconds; build and checks under 1 second, apart from the names check. |

### What was not tested

- **Browsers:** only Chrome, headless. Not Firefox, Safari, Edge or a real phone.
- **Real use:** no one has clicked through it by hand, used it from the keyboard or on a touch screen.
- **The model:** the sample narrative was written by hand by someone who knew the placeholder syntax. Whether a model writes placeholders correctly from the skill's instructions is the open part of S2.
- **Claude desktop:** nothing has been run there (PORT-1).
- **Chart colours:** the three series colours pass the colour-blindness checks we ran. Two of them have low contrast against white, which the table under each chart is there to cover. The skill's template has since been restyled ([D11](../Project/Decision-Log.md)): the alerts series is now `#EC6122`, which passes the same checks against the confirmed blue and reaches 3.3:1 against white. The prototype in `_prototype/` keeps the earlier look.

### What it showed about the design

- **The reporting-date curve is incomplete too.** Its last two days still hold cases awaiting a test. The prototype shades both curves and says why in each case.
- **Placeholders cover figures, not names or judgements.** Ward names typed into the narrative, and phrases such as "more than double", are not checked by anything. The sample narrative showed the risk: it first said cases had risen "in every week", which is false for the final part week, and no check caught it. A person's review is still needed for every sentence.
- **The ward table works better beside the map than in an annex.** Selecting a ward then shows its row at once. DEG-2 should be changed to say the table prints after the map.
- **On a phone the charts scroll sideways** and their text is small. The page now opens them at the most recent dates. OUT-7 is only partly met.
- **Definitions fit as fold-out text** on each headline indicator, and need no script (INT-7).

Not built in the prototype: the zone selector (INT-8), the ward panel (INT-9), CSV download (INT-11), and keyboard access to individual chart bars (the ward shapes on the map can be reached).

## What this changes elsewhere

- [Skill Design](../Skill/Skill-Design.md): the folder, outputs and steps now describe an HTML build, not markdown and PNG figures.
- [Report Structure](Report-Structure.md): unchanged. It says what each section contains; this page says how the file carries it.
- [MCP Server](../Architecture/MCP-Server.md): the per-indicator response proposed there is reused as the indicator shape here (DAT-8). That page now points back to this one.

## Next steps for the spec

1. Team opens the prototype report, then reviews the requirements and the open decisions, and strikes or reprioritises.
2. Someone opens the prototype in Firefox, Safari and on a phone, and tries it from the keyboard.
3. Try a skill folder as a ZIP in the Claude desktop app (PORT-1), once the baseline has been run and the skill folder may exist.
4. Fix the indicators file schema. The prototype's `out/indicators.json` is a working first version.
