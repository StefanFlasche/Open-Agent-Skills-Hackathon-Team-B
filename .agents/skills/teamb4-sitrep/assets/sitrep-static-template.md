# {{meta.disease}}, {{meta.place}}: External Situation Report {{set.number}}

**Date of issue:** {{set.issued}} · **Data as reported by:** {{date:meta.cutoff}} · **Issued by:** {{meta.issuer}}

| Confirmed cases | New cases, latest {{meta.period_days}} days | Deaths | Deaths ÷ cases with a known outcome | Areas with cases in the latest period |
|---|---|---|---|---|
| {{counts.cases}} | {{counts.cases_period}} | {{severity.deaths}} | {{severity.cfr_resolved}}% | {{counts.areas_affected_period}} of {{counts.areas_total}} |

## 1. Situation update

<!-- WRITE: 2–3 short paragraphs. Scale and trend (latest period vs previous, by reporting date), where (areas with the most cases and the highest rates, new areas), who (age and sex), severity (deaths as counts; both fatality ratios with denominators; admissions; bed use if known). Name the data cut-off. Do not describe the shaded onset days as a decline. Use only numbers from indicators.json. -->

{{fig:epicurve}}

{{?figures.map}}{{fig:map}}{{/figures.map}}

### Cases by {{meta.labels.area2}}

{{table:areas_top}}

<!-- WRITE: one sentence on what the table shows; note small populations if flagged. -->

### Key figures

{{table:headline}}

{{?figures.age_sex}}{{fig:age_sex}}{{/figures.age_sex}}

{{table:severity}}

## 2. Actions to date

{{?actions}}{{list:timeline}}{{/actions}}

## 3. Public health response

{{?actions}}{{table:actions}}

No information was received for these pillars; add it or state "no information received" before release:

{{list:no_info}}{{/actions}}

<!-- WRITE: for each pillar in this order, 2–5 bullets, past tense, with dates and counts: Coordination; Surveillance; Contact tracing; Laboratory; Case management; Infection prevention and control; Vaccination; Points of entry; Risk communication and community engagement; Safe and dignified burials (if relevant); Operations support and logistics; PSEAH; Funding. Only facts from the data or the actions log; mark logged items with their source. -->

## 4. Situation interpretation

<!-- WRITE: one paragraph. What the trend means, the main risks (cite the risk register levels if available), the main gaps, and the priorities for the coming week. Separate what the data show from judgement. -->

{{?risk}}{{table:operational_risks}}{{/risk}}

## 5. Data notes and limitations

{{list:flags}}

<!-- WRITE: 3–5 bullets: data source, cleaning (de-duplication, standardisation), completeness of key fields, what is not assessed. -->

## Contacts

<!-- WRITE: names and roles supplied by the user, or delete this section. Never invent contacts. -->
