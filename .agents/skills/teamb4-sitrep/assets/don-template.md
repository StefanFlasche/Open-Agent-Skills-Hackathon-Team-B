<p class="eyebrow">Disease Outbreak News</p>

# {{meta.disease}} – {{set.country_title}}

<p class="dateline">{{set.published}}{{?set.don_id}} | {{set.don_id}}{{/set.don_id}}</p>

## Situation at a glance

<!-- WRITE: one paragraph, 80–220 words. Who notified whom and when (IHR channel if known); what was found (cases, deaths, where, over what period, data cut-off {{date:meta.cutoff}}); what is being done in one clause; WHO's overall risk at national, regional and global level in one sentence (from the risk table; "not assessed" levels must not be invented). -->

## Description of the situation

<!-- WRITE: 3–6 paragraphs, past tense, dated. Timeline of detection and notification; case counts with classification and the date they refer to; deaths as counts with the fatality ratio and its denominator; geographic spread (first-level areas, the most affected); the most recent period; age and sex; severity; testing, contacts and vaccination. Numbers must match indicators.json. -->

{{fig:epicurve}}

{{table:areas1}}

*Table 1. {{meta.labels.area1}} totals of {{meta.case_label}} cases, deaths among {{meta.case_label}} and suspected cases, and cases reported in the most recent {{meta.period_days}} days, as of {{date:meta.cutoff}}.*

{{?figures.map}}{{fig:map}}{{/figures.map}}

## Epidemiology

<!-- WRITE: background on the disease from authoritative, cited sources: pathogen, transmission, incubation, clinical picture, severity, vaccines and treatment. Then one sentence on features observed in this outbreak. -->

## Public health response

<!-- WRITE: an introductory sentence naming the authorities and WHO, then bullets of measures, past tense, with dates and counts. Only actions in the data or the actions log. -->

## WHO risk assessment

<!-- WRITE: one paragraph per risk category: the level and why (hazard, exposure, context). Levels and confidence exactly as in risk/risks.rendered.json; categories not assessed are completed by the assessors, never guessed. -->

## WHO advice

<!-- WRITE: standard advice for the disease from WHO guidance (surveillance, case management, IPC, contacts, vaccination, risk communication, IHR notification), then WHO's position on travel and trade. -->

## Further information

<!-- WRITE: list of links to WHO fact sheets, guidance, situation reports and earlier DONs; do not invent URLs. -->

<p class="citation">Citable reference: World Health Organization ({{set.published}}). Disease Outbreak News; {{meta.disease}} – {{set.country_title}}.{{?set.url}} Available at: {{set.url}}{{/set.url}}</p>
