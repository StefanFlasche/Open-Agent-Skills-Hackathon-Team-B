# Goals and Scope

Status: **Proposed.** The direction (a SitRep skill backed by an MCP server on Cloudflare) is the team's. The detail below is a first draft for the team to confirm or change.

## Goal

Give an AI assistant what it needs to produce a **Situation Report (SitRep)** for the Kirmi City H5N12 outbreak that a decision-maker in the Ministry of Health could act on: accurate, consistent from run to run, honest about uncertainty, and safe with personal data.

## Who reads the SitRep

| Reader | What they need from it |
|---|---|
| Incident manager, Ministry of Health | The situation in one page: is it getting worse, where, and what needs a decision today |
| Health zone and ward response leads | Their area compared with others; gaps in investigation, vaccination and follow-up |
| Hospital and case management leads | Admissions, bed pressure, where the referral hospital stands |
| Partners and technical teams | Consistent indicators and definitions, with data caveats stated |

Their common trait: they have little time and were not in the analysis. The report must make sense read cold.

## Why a skill is needed

Without guidance, an assistant given this workbook is likely to make mistakes that change the message of the report. We have confirmed each of these is possible with our data (see [Analytical Pitfalls](../Data/Analytical-Pitfalls.md)):

- counting 52,957 rows as 52,957 alerts, or de-duplicating only exact copies;
- reporting that cases are falling, because the most recent days are incomplete;
- quoting a case fatality ratio that ignores cases whose outcome is not yet known;
- claiming the vaccine does not work, or works, from a crude comparison;
- printing names or record-level detail in a report.

The no-skill baseline run will show which of these actually happen. That evidence should drive what the skill says.

## What "good" looks like

Draft success criteria. They need to be checkable from the outputs, because that is what the skill template asks for.

1. **Headline figures match the reference values** on [Epi Snapshot](../Data/Epi-Snapshot.md) within a stated tolerance, and the report states how duplicates were handled.
2. **The trend statement is correct**: the report says the outbreak is growing, and does not present incomplete recent days as a decline.
3. **Every indicator has a definition, a denominator and a date range**, and the data cut-off is stated on the first page.
4. **Caveats are present where they matter**: reporting delay, pending outcomes, small numbers, confounded comparisons.
5. **No personal data**: no names or record identifiers anywhere in the output.
6. **A decision-maker can find the key messages in under a minute**: highlights first, detail after.

## In scope

- A SitRep for a given data cut-off date, from the processed workbook and boundary files.
- Standard sections and indicators, defined on [Report Structure](../SitRep/Report-Structure.md) and [Indicator Catalogue](../SitRep/Indicator-Catalogue.md).
- Charts and maps that support the text, delivered as one interactive, self-contained HTML file. See the [Specification](../SitRep/Specification.md).
- A statement of limitations and a list of what a person must check before the report is issued.

## Out of scope, unless we decide otherwise

- Cleaning the raw workbook (Domain 1).
- New modelling: reproduction numbers, forecasts, vaccine effectiveness estimates (Domain 3). The SitRep can report these if another team's output supplies them.
- A live dashboard. The interactive HTML report (decision D5) is not one: it is a snapshot for one cut-off date, with the data fixed in the file, no server and no refresh.

## Dependencies on other domains

A real SitRep draws on descriptive epidemiology and modelling. We need to decide whether our skill computes its own indicators from the processed workbook, consumes outputs from the Domain 2 and 3 skills, or does both. This is listed in [Open Questions](Open-Questions.md).
