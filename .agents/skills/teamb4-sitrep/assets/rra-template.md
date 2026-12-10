# Rapid Risk Assessment: {{meta.disease}}, {{meta.place}}

**Date of assessment:** {{set.date}} · **Version:** {{set.version}} · **Data as reported by:** {{date:meta.cutoff}}
{{?set.previous}}**Previous versions:** {{set.previous}}{{/set.previous}}

{{risk.status}}

## Overall risk and confidence

{{table:risk_overall}}

*Definitions of the categories: Table 1 at the end of the document. Confidence reflects the quality and completeness of the information available.*

## Risk statement

<!-- WRITE: 3–6 paragraphs following references/risk-method.md. What has happened since the last assessment (or since the event began); scale and trend with numbers and dates; geographic spread; severity (deaths as counts, fatality ratios with denominators); drivers of transmission; response and its gaps; why each category's overall risk is what it is; the confidence and its reason. Numbers must match indicators.json. -->

## Risk questions

{{table:risk_questions}}

### Risk to human health
<!-- WRITE: rationale, 2–4 sentences per category assessed: the evidence that decides the score and what would change it. -->

{{list:risk_evidence_Q1}}

### Risk of event spread
<!-- WRITE: rationale per category. Spread beyond the data's area needs mobility and connectivity information: say where it came from. -->

{{list:risk_evidence_Q2}}

### Risk of insufficient control capacities
<!-- WRITE: rationale per category, using the capacity gaps listed. -->

{{list:risk_evidence_Q3}}

## Major actions recommended by the risk assessment team

<!-- WRITE: keep the checkbox list. Tick ([x]) only the actions the assessment team has agreed; give a timeframe (Immediate, within 24–72 hours, Not applicable). Do not tick on your own judgement. -->

- [ ] Refer the event to the Director-General for determination of a public health emergency of international concern (Article 12, IHR) — timeframe:
- [ ] Immediate activation of the emergency response framework (incident management system) — timeframe:
- [ ] Recommend a grading call — timeframe:
- [ ] Immediate support to the response within the limit of the Contingency Fund for Emergencies, no grading at this time — timeframe:
- [ ] Rapidly seek further information and repeat the risk assessment (including field assessment) — timeframe:
- [ ] Support preparedness in countries at risk — timeframe:
- [ ] Monitor the event through routine procedures — timeframe:

### Immediate actions

<!-- WRITE: numbered list of 4–8 concrete actions, each tied to a risk or gap above (surveillance, contact tracing, laboratory, case management and IPC, vaccination, risk communication, cross-border, logistics, funding). -->

## Supporting information

### Hazard assessment
<!-- WRITE: the pathogen: transmission routes, incubation period, clinical severity, at-risk groups, vaccines and therapeutics. From cited sources, not the data. -->

### Exposure assessment

{{table:headline}}

{{fig:epicurve}}

{{?figures.map}}{{fig:map}}{{/figures.map}}

{{table:areas_top}}

<!-- WRITE: who is exposed, where and how, with the figures above: scale, trend (by reporting date), spread, age and sex, severity, under-detection (serosurvey if available), contacts. -->

### Context assessment
<!-- WRITE: history of similar events; health system and response capacity; security, access and population movement; gatherings; information from the response (actions table below). Add a historical comparison table if the user supplies earlier outbreaks. -->

{{?actions}}{{table:actions}}{{/actions}}

### Capacities and vulnerabilities

| Capacities | Vulnerabilities |
|---|---|
| <!-- WRITE: bullet-style text, separated by <br> or '; ' --> | <!-- WRITE --> |

### Limitations of the data

{{list:flags}}

## Annex

### Table 1: Definitions of terms used in the risk assessment categories

<!-- WRITE: define each category used in "Overall risk" (for example, the affected area; areas with cases but no community transmission; well-connected areas with low response capacity; well-connected areas with high capacity; all others). Define community transmission as the assessment team uses it. -->

### References

<!-- WRITE: numbered references for every outside source cited. -->
