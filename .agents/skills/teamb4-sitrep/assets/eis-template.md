# {{set.country}} – {{meta.disease}}

*Draft for posting on the Event Information Site for National IHR Focal Points (restricted). Not for public distribution.*

## Core details

| Field | Value |
|---|---|
| Event ID | {{set.event_id}} |
| Date created | {{set.created}} |
| Last updated | {{set.updated}} |
| WHO Region | {{set.region}} |
| Affected countries/areas | {{set.country}} |
| EIS status | {{set.eis_status}} |
| Verification status | {{set.verification}} |
| Hazard | {{set.hazard}} |
| Syndrome | {{set.syndrome}} |
| Aetiology | {{set.aetiology}} |
| Disease | {{meta.disease}} |
| Laboratory confirmed | {{set.lab_confirmed}} |
| IHR assessment | {{set.ihr_assessment}} |
| WHO IHR Contact Point | {{set.contact_point}} |

## Description of the event

<!-- WRITE: 1–3 short paragraphs for National IHR Focal Points: source and date of the information (notification, verification), what was detected, counts by classification with the "as of" date ({{date:meta.cutoff}}), deaths, places (first-level areas), trend. Use only data numbers and facts the user gives. -->

| Measure | Value |
|---|---|
| Confirmed cases | {{counts.cases}} |
| Cases in the latest {{meta.period_days}} days (previous period) | {{counts.cases_period}} ({{counts.cases_prev}}) |
| Suspected, awaiting test | {{counts.suspected}} |
| Deaths | {{severity.deaths}} |
| Areas with cases in the latest period | {{counts.areas_affected_period}} of {{counts.areas_total}} |

## Public health response

<!-- WRITE: bullets, past tense, dated: national measures and WHO support. Only facts from the data, the actions log or the user. -->

{{?actions}}{{list:timeline}}{{/actions}}

## WHO risk assessment

<!-- WRITE: one paragraph with the risk at national, regional and global level and the confidence, as agreed by the assessors (the rendered risk table below). Then the four IHR Annex 2 questions, each answered Yes / No / Unknown with one sentence of reasoning: (1) Is the public health impact serious? (2) Is the event unusual or unexpected? (3) Is there a significant risk of international spread? (4) Is there a significant risk of international travel or trade restrictions? Answers 3 and 4 need judgement outside the data: ask the user. -->

{{?risk}}{{table:risk_overall}}{{/risk}}

## WHO advice

<!-- WRITE: short bullets for National IHR Focal Points: surveillance and reporting, preparedness, case management and IPC, risk communication, and WHO's position on travel and trade. Cite the WHO guidance used. -->

## Further information

<!-- WRITE: links supplied by the user (DON, guidance). Contact details come only from the user; never copy them from other documents. -->
