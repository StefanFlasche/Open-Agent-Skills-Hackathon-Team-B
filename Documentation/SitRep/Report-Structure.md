# Report Structure

Proposed sections of the SitRep, in order, with what each contains and which data it draws on. Status: **Proposed**. How the HTML file presents them, and which parts are interactive, is on the [Specification](Specification.md).

The structure follows the usual shape of public health outbreak situation reports: highlights, epidemiological situation, response, gaps and actions. Section names can change; the order (summary first, method last) should not.

[[_TOC_]]

## Overview

| # | Section | Length | Main source |
|---|---|---|---|
| 0 | Header | 3 lines | Run parameters |
| 1 | Highlights | 4 to 6 bullets | All |
| 2 | Headline figures | 1 table | Line list, alerts, vaccinations |
| 3 | Epidemiological situation: time | 1 chart, 1 paragraph | Line list, alerts |
| 4 | Epidemiological situation: place | 1 map or table, 1 paragraph | Line list, population, boundaries |
| 5 | Epidemiological situation: person | 1 chart or table, 1 paragraph | Line list, population |
| 6 | Severity and hospital capacity | 1 table, 1 paragraph | Line list, facilities |
| 7 | Surveillance and laboratory | 1 table, 1 paragraph | Alerts, line list |
| 8 | Response: vaccination | 1 table or map, 1 paragraph | Vaccinations, population |
| 9 | Response: contact tracing | 1 small table, 1 paragraph | Contacts |
| 10 | Transmission and outlook | 1 paragraph | Serosurvey; Domain 3 outputs if supplied |
| 11 | Gaps, risks and recommended actions | 3 to 6 bullets | Derived from 3 to 10 |
| 12 | Data notes and limitations | Short list | [Data Quality](../Data/Data-Quality.md) |
| Annex | Ward table | 1 table, 30 rows | All |

Sections 0 to 2 are the first page and must make sense without the rest.

## 0. Header

| Element | Example |
|---|---|
| Title | Pandemic influenza A(H5N12), Kirmi City: Situation Report |
| Report number and issue date | No. N, issued 29 April 2026 |
| Data cut-off | Data to the end of 28 April 2026 (extract taken 29 April) |
| Reporting period | 22 to 28 April 2026, compared with 15 to 21 April |
| Issuer | Ministry of Health, Ostloora |
| Status line | Draft for review, generated with AI assistance |

The cut-off and the reporting period must be stated exactly. Both are parameters of the run, not assumptions.

## 1. Highlights

Four to six bullets a decision-maker can read in under a minute. Each is one finding with one number, written so it could be quoted alone.

Should cover, in this order where they apply: direction of the outbreak; where it is worst; who is most affected; pressure on hospitals; state of the response; the most important caveat.

Rules:

- Lead with the trend, stated from complete data.
- No more than one number per bullet, two at most when comparing periods.
- No hedging words where the data is clear; a plain caveat where it is not.

## 2. Headline figures

One table: indicator, cumulative, this period, previous period, change.

Rows: alerts raised; confirmed cases; suspected cases awaiting test; hospital admissions; deaths; vaccine doses; contacts listed. Definitions are in the [Indicator Catalogue](Indicator-Catalogue.md). Reference values are on the [Epi Snapshot](../Data/Epi-Snapshot.md#headline-figures).

## 3. Time

**Chart.** Epidemic curve: confirmed cases per day by date of onset, with suspected stacked on top in a lighter shade, and the last 7 to 10 days marked as incomplete. Annotate the start of vaccination (24 March).

**Second series or small chart.** Confirmed cases by date of reporting, or validated alerts per day, to show the recent trend without the reporting-delay artefact.

**Text.** When it started; how fast it has grown; what the last period shows; the positivity trend. State how many cases have no onset date.

**Must not** describe the fall in recent onset-date counts as a decline. See [pitfall 1](../Data/Analytical-Pitfalls.md#1-the-recent-decline-that-is-not-a-decline).

## 4. Place

**Map or table.** Confirmed cases per 100,000 by ward (cumulative), and confirmed cases in the last 7 days by ward. A health zone table in the body; the 30-ward table in the annex.

**Text.** Which zones and wards carry the most cases; where the increase is fastest; any ward that departs from the pattern.

**Must** show counts alongside rates and flag small populations. Consider noting the investigation rate where a ward's case rate looks low.

## 5. Person

**Chart or table.** Confirmed cases by age group and sex, with rate per 100,000 by age group. Use the population sheet's age groups (0 to 4, 5 to 14, 15 to 64, 65 and over) for rates; a finer breakdown is fine for counts.

**Text.** Which ages are most affected; which ages have the most severe illness.

**Must** show "unknown" age and sex as their own category.

## 6. Severity and hospital capacity

**Table.** Admissions and deaths: cumulative and this period; by age group.

**Capacity.** Estimated patients in hospital against outbreak beds, by hospital or for the referral hospital plus all others.

**Text.** Deaths as a count and by week. If a fatality ratio is given, both versions with denominators. The capacity estimate with its caveats.

**Must not** present a single unqualified CFR, or the bed estimate as a measured occupancy.

## 7. Surveillance and laboratory

**Table.** The funnel: alerts, investigated, validated, tested, confirmed, for the period and cumulative. Investigation rate by health zone, and the wards below 90%.

**Text.** Whether surveillance is keeping up; where alerts are going uninvestigated; positivity; time from onset to reporting and reporting to test; number awaiting test.

**Must** describe suspected cases as awaiting test, not as a backlog, unless the data shows delays lengthening.

## 8. Vaccination

**Table or map.** Doses given (cumulative, period); coverage by health zone; wards with high case rates and low coverage.

**Text.** Daily supply; coverage; where doses are going; how long full coverage would take at the current rate.

**Must not** estimate or imply vaccine effectiveness from the line list. See [pitfall 4](../Data/Analytical-Pitfalls.md#4-vaccine-effectiveness-from-a-crude-comparison).

## 9. Contact tracing

**Table.** Contacts listed; contacts per confirmed case; under active follow-up; lost to follow-up; became cases.

**Text.** Whether contact listing is keeping pace with cases; the share lost.

**Must** say how "under active follow-up" is defined, because the register does not close follow-up.

## 10. Transmission and outlook

**Text only, short.** What can be said from descriptive data: doubling time of reported cases; the serosurvey finding that most infected contacts were never notified.

If outputs from the modelling domain are supplied (reproduction number, projections, vaccine impact), report them here with their source and date. If not, say that no model estimates were available. Do not generate projections.

## 11. Gaps, risks and recommended actions

Three to six bullets. Each names a specific gap found in sections 3 to 10 and, where the data supports it, the action it points to. For example: wards with low investigation rates; wards with high incidence and low vaccine coverage; hospitals over capacity; contact tracing coverage.

These are **suggestions for the incident team to consider**, phrased as such. The skill should not issue instructions or make resource decisions.

## 12. Data notes and limitations

A short, fixed-format list:

- source file and extract date;
- number of duplicate rows removed and the method in one line;
- completeness of key fields (onset date, age, sex, outcome);
- the difference from any previously published totals;
- which recent data is incomplete;
- what was not assessed (for example vaccine effectiveness);
- what a person must check before release.

## Annex: ward table

All 30 wards: population, confirmed (cumulative and period), rate, deaths, investigation rate, vaccine coverage. Sorted by health zone then ward, or by cumulative cases.

## Variants to consider

| Variant | Content | When |
|---|---|---|
| Full SitRep | All sections | Default |
| One-page brief | Sections 0 to 2 and 11 | For senior readers |
| Zone SitRep | Same structure filtered to one health zone | For zone leads |

Whether we build more than the first is an [open question](../Project/Open-Questions.md).
