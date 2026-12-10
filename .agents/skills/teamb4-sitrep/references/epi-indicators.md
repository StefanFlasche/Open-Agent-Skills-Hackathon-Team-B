# Indicator definitions

Every value is computed by `scripts/epi_indicators.py`. "Cases" means the classifications in `case_classes` (default confirmed; confirmed and probable for Ebola-style reporting). Period = the `period_days` days ending at the cut-off; previous = the same length before it.

| Key in indicators.json | Definition | Caveat |
|---|---|---|
| counts.cases | Records with a case classification | Not infections: only people detected and tested |
| counts.cases_period / _prev / _change_pct | Cases by **reporting date** in the period and previous period; change blank if previous < 10 | Use this, not onset date, for the trend |
| counts.suspected | Classification suspected | Usually the latest reports awaiting a test |
| counts.incidence_per_100k | cases ÷ population × 100,000 | Needs population |
| counts.validated_change_pct | Change in validated alerts, period vs previous | Not affected by reporting delay: best trend check |
| areas[].rate | Cases per 100,000 in the area | Show the count beside it; `small_population` flags small areas |
| areas[].investigation_rate | Alerts investigated ÷ alerts | Low rate → fewer cases found |
| areas[].coverage | Doses ÷ population | Assumes one dose per person |
| person.median_age | Median, 25th and 75th percentile age of cases, n | |
| severity.deaths | Deaths among cases and suspected (outcome died) | Count first; deaths among "not a case" reported separately |
| severity.cfr_all_cases | Deaths among cases ÷ all cases | Understates while outcomes are pending |
| severity.cfr_resolved | Deaths among cases ÷ cases with an outcome | Biased by timing; always give with cfr_all_cases |
| severity.outcome_pending_pct | Cases with no outcome | |
| severity.estimated_in_hospital, estimated_bed_use_pct | Admitted, no outcome and no outcome date, ÷ outbreak beds | An estimate; check against bed returns |
| surveillance.positivity_* | Cases ÷ (cases + not a case) by test date | State the date basis |
| surveillance.investigation_rate, areas_below_90pct | From the alerts table | 90% is a working threshold, not an official target |
| delays.onset_to_report etc. | Median, IQR, n in days | Truncated for recent cases |
| meta.incomplete_days | 90th percentile of onset-to-report delay, 7–21 days | Shade these days on any onset curve |
| growth.doubling_days | ln 2 ÷ slope of log daily cases by onset, 14 days ending before the incomplete period | Descriptive only; not Rt |
| vaccination.* | Doses, coverage, areas reached, mean daily doses, days to full coverage at current supply | Days to full coverage is illustrative |
| contacts.active | Under follow-up and last contact (or first, if blank) within the follow-up window | Registers often never close follow-up |
| contacts.per_case, lost_pct, became_cases | | |
| serosurvey.positive_pct, never_notified_pct | Antibody-positive; of those, share never notified as cases | Survey population only, not area-wide |
| completeness | Share of records with each key field | Report in data notes |

## Deliberately not computed
Vaccine effectiveness, reproduction number, projections, infection fatality ratio. These need models; quote them only from a named modelling source.
