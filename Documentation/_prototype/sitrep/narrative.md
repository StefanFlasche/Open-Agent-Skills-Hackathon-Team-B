<!--
SAMPLE NARRATIVE, written by hand for the prototype. In the skill, the model writes this file.

Rules this file follows (Specification NAR-1 to NAR-6):
- One block per section, under a "## key" heading. Blocks are paragraphs or "- " bullets. **bold** is allowed.
- Figures are never typed. A placeholder names where the figure comes from and the build script fills it in:
    {{C2}}                     an indicator's value
    {{C2.previous}}            another field of that indicator (previous, numerator, denominator, q1, q3, ...)
    {{C2.change}}              change against the previous period, as a percentage without sign
    {{ward:Dabel.confirmed}}   a cell of the ward table (also zone:, age:, sex:, hospital:)
    {{param:follow_up_days}}   a build parameter
    {{period}} {{previous_period}} {{cut_off}}   the dates
- The check flags any digit that did not come from a placeholder. Allowed as typed text: H5N12, "100,000" as a rate unit, and age-group labels.
- No decline is claimed from recent onset dates. No vaccine effectiveness. No fatality ratio without its caveat.
- Actions are suggestions for the incident team to consider.
-->

## highlights

- **The outbreak is growing quickly.** {{C2}} confirmed cases were reported in the seven days to {{cut_off}}, up from {{C2.previous}} in the seven days before.
- **Every ward is affected.** Dabel ({{ward:Dabel.confirmed}}) and Ilvelko ({{ward:Ilvelko.confirmed}}) have the most confirmed cases, and Lifelo health zone has the highest rate.
- **Children are most affected.** The rate in children under five is {{age:0-4.rate_per_100k}} per 100,000, against {{age:15-64.rate_per_100k}} in adults aged 15-64.
- **Hospitals are close to full.** An estimated {{S8}} patients are in hospital against {{S9.denominator}} outbreak beds, and the referral hospital is over capacity. This is an estimate and needs checking against bed returns.
- **Vaccination is limited by supply.** {{X3}} of the population has had a dose, at {{X2d}} doses a day.
- **The most recent figures are incomplete.** Counts by onset date for the last week will rise as reports arrive. They do not show a decline.

## time.shows

Confirmed cases have risen in every complete week of the outbreak. {{C2}} were reported in {{period}}, against {{C2.previous}} in {{previous_period}}, a rise of {{C2.change}}. Validated alerts, the timeliest signal, rose from {{V4.previous}} to {{V4}} over the same periods.

{{V7p}} of tests in the period were positive, against {{V7}} for the outbreak as a whole. {{meta:confirmed_without_onset_date}} confirmed cases have no onset date and are missing from the onset-date curve.

## time.means

Transmission is still increasing. The lower bars at the right of the onset-date curve are cases that have not been reported yet, not a slowdown. In the most recent fortnight with complete data, confirmed cases doubled about every {{C9}} days.

## place.shows

All {{C7}} wards have confirmed cases. Dabel has {{ward:Dabel.confirmed}} and Ilvelko {{ward:Ilvelko.confirmed}}, the most of any ward. By health zone, Lifelo has the highest rate ({{zone:Lifelo.rate_per_100k}} per 100,000) and Ostan the lowest ({{zone:Ostan.rate_per_100k}}).

Feka has the highest ward rate, but only {{ward:Feka.population}} residents, so its rate moves a long way on a few cases.

## place.means

Lower rates may partly reflect weaker detection. Ostan and Lifelo investigate fewer of their alerts ({{zone:Ostan.investigation_rate_pct}} and {{zone:Lifelo.investigation_rate_pct}}) than Mita ({{zone:Mita.investigation_rate_pct}}).

## person.shows

Half of confirmed cases are aged {{P3}} or younger. Rates are highest in children under five ({{age:0-4.rate_per_100k}} per 100,000) and in those aged 5-14 ({{age:5-14.rate_per_100k}}), more than double the rate in adults aged 15-64 ({{age:15-64.rate_per_100k}}).

{{sex:Female.confirmed}} confirmed cases are female and {{sex:Male.confirmed}} male. Sex is not recorded for {{sex:Unknown.confirmed}}, and age is not recorded for {{age:Unknown.confirmed}}.

## person.means

Admission is most common at the extremes of age: {{age:0-4.admitted_pct}} of confirmed cases under five and {{age:65+.admitted_pct}} of those aged 65+ were admitted. Settings with many young children may be important for spread, but this data cannot show where people were infected.

## severity.shows

{{S1}} people with confirmed or suspected infection have died, {{S2}} of them in {{period}} against {{S2.previous}} in {{previous_period}}. {{S3}} have been admitted to hospital, {{S4}} of them in the period.

{{S6}} of all confirmed cases have died. Among confirmed cases whose outcome is known, the figure is {{S7}}. Neither is a reliable fatality estimate alone: the first understates because many outcomes are not yet known, and the second depends on which outcomes are recorded first.

An estimated {{S8}} patients are in hospital against {{S9.denominator}} outbreak beds ({{S9}}). The referral hospital has an estimated {{hospital:Referral hospital.estimated_patients}} patients for {{hospital:Referral hospital.beds}} beds.

## severity.means

Deaths lag behind cases, so they are likely to keep rising for some time even if transmission slows. Bed pressure is the most immediate constraint. The estimate comes from the line list, not from bed returns, and needs confirming before it is used for decisions.

## surveillance.shows

{{V2}} of alerts were investigated, and {{V3}} of those were validated. {{V5}} of {{V5.denominator}} wards investigated under {{param:investigation_target_pct}} of their alerts.

Cases are reported a median of {{V9}} days after symptom onset and tested a median of {{V10}} day after reporting. {{C3}} suspected cases are awaiting a test; all were reported in the last days before the cut-off.

## surveillance.means

Testing is keeping pace with reporting. Where alerts go uninvestigated, cases are being missed, so low case counts in those wards should be read with care.

## vaccination.shows

{{X1}} doses have been given since the campaign began, {{X2}} of them in the period. Supply has been constant at {{X2d}} doses a day. Coverage is {{X3}} city-wide, and ranges from {{X4.lowest.value}} in {{X4.lowest.ward}} to {{X4.highest.value}} in {{X4.highest.ward}}.

## vaccination.means

At the current supply it would take about {{X6}} more days to offer a dose to everyone. {{X5.wards}} combines a high case rate with low coverage.

This report does not assess whether the vaccine is reducing transmission. That needs an analysis that accounts for where and when doses were given.

## contacts.shows

{{T1}} contacts have been listed, {{T2}} for each confirmed case. {{T3}} are under active follow-up, counting those last exposed within {{param:follow_up_days}} days. {{T4}} were lost to follow-up and {{T5}} became cases.

## contacts.means

Fewer than one contact listed per case suggests that contact listing is not keeping up with the number of cases. In a survey of contacts, {{K1}} had antibodies and {{K2}} of those had never been notified as cases, so more contacts have been infected than the register shows.

## outlook

No model estimates (reproduction number, projections, vaccine impact) were supplied for this report, and none are generated here.

From descriptive data alone: confirmed cases were doubling about every {{C9}} days in the most recent fortnight with complete data, and validated alerts rose {{V4.change}} between {{previous_period}} and {{period}}.

## actions

- **Hospital capacity.** Confirm the bed position at the referral hospital, estimated at {{hospital:Referral hospital.use_pct}} of its outbreak beds, and consider where patients can be redirected.
- **Alert investigation.** Consider support for the {{V5}} wards that investigate under {{param:investigation_target_pct}} of their alerts.
- **Vaccine allocation.** Consider whether allocation should favour wards with high rates and low coverage, such as {{X5.wards}}.
- **Contact tracing.** Review capacity: {{T2}} contacts are listed for each confirmed case.
- **Briefings.** Treat the most recent week of onset-date data as incomplete wherever it is quoted.
