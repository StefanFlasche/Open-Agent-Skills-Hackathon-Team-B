# Case fatality ratio, Kirmi City

Extract through 28 April 2026. Package `cfr` version 0.2.0. Estimates are proportions of confirmed or suspected alerts who died, not an infection fatality ratio.

## 1. Question and the estimands

The question is how many people in this line list die. Two crude ratios are reported because a line list sometimes contains only suspected cases, and because suspected cases have not yet been tested.

The confirmed crude CFR is confirmed deaths divided by all confirmed cases. A missing outcome stays in the denominator. This treats every confirmed case as if the outcome were already known. While new cases are still appearing, that ratio is too low: people who fell ill recently have not had time to die.

The confirmed-and-suspected crude CFR is (confirmed deaths + suspected deaths) divided by (confirmed cases + suspected cases). Suspected cases meet the clinical definition and have not yet been tested, so this ratio mixes confirmed infections with illnesses that may later be ruled out. In this extract both groups are present, so the ratio is not a suspected-only CFR.

The delay-adjusted CFR is the primary estimate. It is restricted to confirmed cases. `cfr_static()` divides deaths by the cases who have had time to die, not by every confirmed case. The share who have had time to die is called u_t. It comes from the distribution of days from onset to death.

## 2. Data, last included day, and cohort

The source is `data-scenario-B/processed/outbreak_data_processed_2026-04-29.xlsx`, sheet `linelist`. The raw workbook was not used. The extract is the morning of 29 April 2026, so the last day included is 28 April 2026. No names were copied into these outputs.

The line list has 52,957 rows. Confirmed cases: 8,852, of which 118 died. Suspected cases: 1,972, of which 4 died. These suspected cases stay out of the confirmed crude CFR and out of the delay adjustment. They enter only the confirmed-and-suspected crude CFR. Rows classified Not a case: 42,133, of which 47 died. Those rows are excluded from every ratio, because a negative test is not a case death. Other case classifications: 0.

Crude counts use every confirmed row and every suspected row, including rows with missing dates. The delay-adjusted cohort is narrower, so that each death can be placed on a death date and each case on an onset date.

Confirmed cases with no onset date, excluded from the delay adjustment only: 471. Confirmed deaths with no usable death date, or with death before onset, excluded from the delay adjustment only and kept in the crude numerator: 15. The delay-adjusted cohort has 8,373 confirmed cases and 103 deaths. The daily series sums to the same counts. The all-row confirmed crude CFR, which is the headline crude ratio, is 1.3% (95% CI 1.1% to 1.6%). It uses 118 deaths and 8,852 confirmed cases.

Missing id values: 3,734. Extra rows whose non-missing id was already seen: 486. Duplicates are kept in the primary estimate, because the data dictionary defines one row as one validated alert. The one-row-per-id sensitivity is in section 7.

Age groups match the census sheet: 0-4, 5-14, 15-64, and 65 years and over. Missing age is its own row. The line list records sex as f or m, not gender. Results are stratified by sex, and missing sex is its own row. Nothing was imputed.

## 3. Why cfr::cfr_static was selected

`cfr_static()` from the `cfr` package, version 0.2.0, is the adjusted-CFR method. It implements Nishiura, Klinkenberg, Roberts, and Heesterbeek, "Early epidemiological assessment of the virulence of emerging infectious diseases: a case study of an influenza pandemic," PLoS ONE 4(8): e6852 (2009), https://doi.org/10.1371/journal.pone.0006852. That paper estimates the confirmed CFR while an epidemic is still underway, which is this extract: cases were still being reported through 28 April 2026, and many confirmed cases have no outcome yet.

The package was selected because the estimand is an absolute confirmed CFR, the method is peer-reviewed for pandemic influenza, and the function returns a maximum-likelihood estimate with a 95% interval. The crude intervals are Clopper-Pearson intervals from `binom.test()`, which is what `cfr_static()` uses when no delay density is passed. The adjusted interval is a profile likelihood. With this many cases and an estimate below 0.05, the package uses the Poisson approximation of that profile likelihood. The interval treats the onset-to-death distribution as known. Section 7 checks that assumption by refitting at the ends of the delay-mean interval.

`coarseDataTools::EMforCFR` was not used. It implements Reich, Lessler, Cummings, and Brookmeyer, Biometrics (2012), for the relative CFR between two groups when reporting rates change over time. It does not estimate the absolute CFR asked for here.

## 4. Onset-to-death and reporting delay

Both delays were fitted on the confirmed delay-adjusted cohort. Confirmed cases exist, so suspected cases were not used for the delay.

Onset to death is `date_outcome` minus `date_onset` among confirmed deaths in that cohort (n = 103). The observed median is 9.0 days and the observed mean is 9.81 days. A person with onset date s can only be seen to die if death falls on or before 28 April 2026, so the likelihood is right-truncated at tau = T - s. The truncated gamma used for adjustment has shape 5.333 and scale 2.529 (R's `dgamma` parameterisation, mean = shape x scale = 13.49 days, 95% interval 11.28 to 16.12 days). right-truncated gamma. Same-day delays: 0. Those zeros stay in the observed mean and median. In the continuous likelihood they are entered as 0.5 day, because a gamma density is zero at exactly 0.

Reporting delay is `date_reporting` minus `date_onset` among confirmed cases in the cohort with both dates in order (n = 7,899). The observed median is 4.0 days and the observed mean is 4.14 days. The right-truncated gamma mean is 5.22 days (95% interval 5.11 to 5.34; shape 2.311, scale 2.260). This delay was not passed to `cfr_static()`. Death dates exist, so the delay that adjusts the CFR is onset to death. The reporting delay answers a different question: how long after onset a confirmed case was investigated and entered on the line list.

The source of both parameters is this line list, not the literature. There were more than 20 usable observations for each.

## 5. Overall results

Confirmed crude CFR: 1.3% (95% CI 1.1% to 1.6%), from 118 deaths among 8,852 confirmed cases. The interval is a Clopper-Pearson interval from `binom.test()`.

Confirmed-and-suspected crude CFR: 1.1% (95% CI 0.9% to 1.3%), from 122 deaths among 10,824 confirmed and suspected cases. This is the inclusive ratio, not a suspected-only ratio, because confirmed cases are present. The interval is a Clopper-Pearson interval from `binom.test()`.

Delay-adjusted CFR among confirmed cases: 2.9% (95% CI 2.4% to 3.5%), from 103 deaths among 8,373 confirmed cases with usable dates. Poisson approximation of the profile likelihood, because there are at least 100 cases and the estimate is below 0.05. The adjusted estimate is higher than the confirmed crude estimate. That direction is expected while cases are still increasing, if the adjustment is doing what it should: recent cases who have not had time to die are not all counted as survivors. At the last included day, u_t is 0.425, so about 42.5% of confirmed cases in the delay-adjusted cohort are estimated to have had time to die if they were going to die.

## 6. Age and sex

Crude ratios use every confirmed or suspected row in the stratum. The adjusted ratio uses the date-complete confirmed rows in that stratum. A stratum with at least 20 deaths with usable dates has its own onset-to-death gamma. Otherwise the pooled confirmed gamma is used.

### Age

| Stratum | Confirmed deaths / cases | Crude confirmed CFR (95% CI) | Suspected deaths / cases | Crude confirmed + suspected CFR (95% CI) | Adjusted CFR (95% CI) |
|---|---:|---:|---:|---:|---:|
| 0-4 | 40 / 1,567 | 2.6% (1.8% to 3.5%) | 1 / 288 | 2.2% (1.6% to 3.0%) | 5.6% (4.0% to 7.5%) |
| 5-14 | 33 / 3,051 | 1.1% (0.7% to 1.5%) | 1 / 542 | 0.9% (0.7% to 1.3%) | 2.3% (1.6% to 3.2%) |
| 15-64 | 27 / 3,368 | 0.8% (0.5% to 1.2%) | 2 / 940 | 0.7% (0.5% to 1.0%) | 1.6% (1.0% to 2.3%) |
| 65+ | 9 / 396 | 2.3% (1.0% to 4.3%) | 0 / 100 | 1.8% (0.8% to 3.4%) | 5.1% (2.4% to 9.2%) |
| Missing | 9 / 470 | 1.9% (0.9% to 3.6%) | 0 / 102 | 1.6% (0.7% to 3.0%) | 4.2% (1.9% to 7.8%) |

### Sex

| Stratum | Confirmed deaths / cases | Crude confirmed CFR (95% CI) | Suspected deaths / cases | Crude confirmed + suspected CFR (95% CI) | Adjusted CFR (95% CI) |
|---|---:|---:|---:|---:|---:|
| Female | 60 / 4,357 | 1.4% (1.1% to 1.8%) | 4 / 969 | 1.2% (0.9% to 1.5%) | 2.9% (2.2% to 3.7%) |
| Male | 50 / 3,989 | 1.3% (0.9% to 1.6%) | 0 / 903 | 1.0% (0.8% to 1.3%) | 2.8% (2.0% to 3.6%) |
| Missing | 8 / 506 | 1.6% (0.7% to 3.1%) | 0 / 100 | 1.3% (0.6% to 2.6%) | 3.4% (1.5% to 6.7%) |

The highest adjusted CFR by age is 0-4. The highest adjusted value in the sex table is Missing, which is the residual group with sex not recorded. Among cases with sex recorded, the adjusted CFR is 2.9% in females and 2.8% in males. Strata without an adjusted estimate: none.

## 7. Sensitivities

Resolved-outcome ratio, confirmed: 2.4% (95% CI 2.0% to 2.8%), from 118 deaths among 4,980 cases with outcome died or recovered. Resolved-outcome ratio, confirmed and suspected: 2.2% (95% CI 1.9% to 2.7%). These are not headlines. They are biased upward if deaths are recorded sooner than recoveries. Both intervals are Clopper-Pearson intervals from `binom.test()`.

Collapsing to one row per non-missing id (keeping a death if any row for that id died) gives a confirmed crude CFR of 1.3%, a confirmed-and-suspected crude CFR of 1.1%, and an adjusted CFR of 2.9%. Relative changes from the primary estimates are 0.1%, 0.1%, and 0.0%. No overall CFR changes by more than 10% relative, so the duplicate ids do not overturn the primary estimates. Blank ids are still separate rows, because they cannot be linked.

The truncated lognormal AIC (487.1) is not more than 2 below the truncated gamma AIC (485.0), so the gamma density was not replaced. No lognormal sensitivity estimate was required.

Holding the gamma shape at 5.333 and changing the scale, the adjusted CFR is 2.4% when the onset-to-death mean is 11.28 days, and 3.7% when the mean is 16.12 days. These are point estimates only. They do not replace the profile-likelihood interval, which treats the delay distribution as known.

## 8. What this does not estimate, and what a person should check

The adjusted 95% interval is conditional on the onset-to-death distribution. The delay-mean sensitivity does not replace a full propagation of delay uncertainty.

The confirmed CFR misses infections that were never tested. The confirmed-and-suspected CFR adds untested alerts, some of which will be classified Not a case after testing, so it is not a cleaner severity estimate. Neither ratio is an infection fatality ratio, and neither measures whether vaccination worked. Both mix early and later care.

One onset-to-death distribution for every age is a strong assumption. Stratum-specific fits were used only where at least 20 deaths had usable dates. Duplicate alert ids and blank ids remain in the primary count. The one-row-per-id sensitivity has to be read before the number is treated as a count of people.

Before these figures are used in a decision, a person responsible for the analysis should check the cohort counts, the sign of the crude-versus-adjusted difference, and that no literature number was introduced. Both delays came from this line list.

Names in the workbook were not written to any output.
