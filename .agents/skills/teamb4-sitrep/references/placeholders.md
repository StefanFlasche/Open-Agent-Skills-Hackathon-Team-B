# Template placeholders

| Placeholder | Result |
|---|---|
| `{{counts.cases}}` | a value from indicators.json by dotted path; numbers get thousands separators |
| `{{headline.cases.period}}` | headline rows are addressed by their id (alerts, validated, cases, suspected, admissions, deaths, doses, …) |
| `{{risk.overall.<category>.level}}`, `{{risk.q.Q1.risk}}` | values from risk/risks.rendered.json |
| `{{set.key}}` | a value given on the command line with `--set key=value` |
| `{{date:meta.cutoff}}` | ISO date as "28 April 2026" |
| `{{fig:epicurve}}` | image and numbered caption from figures/figures.json (keys: epicurve, trend, map, areas, age_sex, deaths, beds) |
| `{{table:headline}}` | headline indicators: cumulative, latest period, previous, change, note |
| `{{table:areas1}}` | totals by first-level area: cases, share, deaths (cases and suspected), latest period, with a total row |
| `{{table:areas}}`, `{{table:areas_top}}` | cases by area (all, or the 10 with most cases) with rates and deaths |
| `{{table:severity}}` | deaths, both fatality ratios, outcome pending, admissions, bed use |
| `{{table:risk_questions}}`, `{{table:risk_overall}}`, `{{table:operational_risks}}` | from the rendered risk assessment |
| `{{table:actions}}` | actions by pillar, data and log, with source |
| `{{table:dq_changes}}`, `{{table:dq_stages}}` | data cleaning changes and checks per stage |
| `{{list:flags}}` | interpretation flags from epi-indicators |
| `{{list:timeline}}`, `{{list:no_info}}` | actions timeline; pillars with no information |
| `{{list:risk_evidence_Q1}}` (Q2, Q3) | evidence bullets for a risk question |
| `--thousands space` | spaces as thousands separators (WHO DON style) |
| `<!-- REVIEW: note -->` | a note for the expert; it is not shown in the page, so pass it to the user |
| `{{?path}} … {{/path}}` | keep the block only if the value exists and is not empty or zero |
| `<!-- WRITE: instruction -->` | left for the writer; while any remain, the tab is shown as an incomplete preview |
