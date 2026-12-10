# Analytical Pitfalls

Mistakes this dataset invites, each with the evidence from our own profiling. These are the things the skill most needs to prevent, and the things to look for first in the no-skill baseline.

[[_TOC_]]

## 1. The recent decline that is not a decline

**The trap.** Plot confirmed cases by date of onset and the curve peaks on 22 April and collapses. A reader concludes the outbreak has turned.

**The evidence.**

| Confirmed cases | 15 to 21 April | 22 to 28 April | Change |
|---|---|---|---|
| By date of onset | 3,329 | 2,028 | −39% |
| By date of reporting | 2,338 | 4,376 | +87% |
| By date of test | 2,209 | 5,114 | +132% |

A case appears in the line list a median of 4 days after onset, and 1 in 20 takes 10 days or more. People who fell ill in the last week are mostly not in the data yet.

The alerts sheet settles it. It counts validated alerts by date of alert and is not affected by the delay:

| Date | Validated alerts that day | Line list records with onset that day |
|---|---|---|
| 14 April | 1,129 | 1,033 |
| 21 April | 1,711 | 1,193 |
| 24 April | 2,089 | 912 |
| 26 April | 2,417 | 522 |
| 28 April | 2,719 | 34 |

Up to about 13 April the two series agree to within about 2% once the 5% of records with no onset date are allowed for. After that the line list falls away while validated alerts keep rising.

**What the skill should do.**

- State the trend from reporting-date counts and from the alerts sheet.
- If it shows an onset-date curve, shade or mark the last 7 to 10 days as incomplete and say why.
- Never describe the last week by onset as a fall.

## 2. Counting rows instead of records

**The trap.** Report 52,957 alerts and 8,852 confirmed cases, or drop exact duplicates and report 52,475 and 8,775.

**The evidence.** The file has about 1,284 duplicate rows in which different cells were blanked, so most are not exact copies. See [Data Quality](Data-Quality.md#duplicates).

**What the skill should do.** De-duplicate with the staged rule first, report the number of rows removed, and report totals that reconcile with the brief (51,673 records, 8,642 confirmed) to within a handful.

## 3. A case fatality ratio that means little

**The trap.** Divide 116 deaths by 8,640 confirmed cases and report a CFR of 1.3%.

**The evidence.**

| Calculation | Result | Problem |
|---|---|---|
| Deaths ÷ all confirmed | 1.3% | 3,770 confirmed cases (44%) have no outcome recorded. Half of all confirmed cases were reported in the last 7 days, and death comes a median of 9 days after onset. Many deaths have not happened yet. |
| Deaths ÷ confirmed with an outcome | 2.4% | Recoveries are recorded a median of 7 days after onset and deaths 9 days, so this is biased too, in a direction that depends on the timing. About 5% of outcomes are blanked at random. |

Neither is "the" CFR. In a fast-growing outbreak the simple ratio understates severity.

There is a second issue. Only people ill enough to raise an alert are in the line list. The serosurvey suggests many infections are never notified (see pitfall 6), so the fatality ratio among all infections is lower than among confirmed cases.

**What the skill should do.** Report deaths as a count first. If it gives a ratio, give both versions, name the denominators, and say that a delay-adjusted estimate belongs to the modelling domain.

## 4. Vaccine effectiveness from a crude comparison

**The trap.** Compare vaccination between confirmed cases and people who tested negative, and announce whether the vaccine works.

**The evidence.** The crude comparison gives a nonsensical answer:

| Vaccinated at least 14 days before onset | Confirmed | Not a case |
|---|---|---|
| Yes | 320 | 469 |
| No | 7,210 | 35,362 |

That is an odds ratio of 3.3, which read naively says vaccination triples the risk. It does not. Two things drive it:

- **Time.** The "not a case" records are spread evenly from 2 March, and vaccination only began on 24 March. Most of them fell ill before they could have been vaccinated. Confirmed cases are concentrated in late April, by when up to 18% of people had been vaccinated.
- **Place.** Vaccination went first, and most, to wards with cases. Dabel has both the highest coverage (22.9%) and the most cases.

Also, `vaccination_status` means vaccinated *at any time before the extract*. Of 7,714 vaccinated records with both dates, 4,938 were vaccinated **after** their symptoms started.

**What the skill should do.** Report doses and coverage as facts. Do not compute vaccine effectiveness. If a Domain 3 estimate is supplied, quote it with its method. The brief itself says the effect on transmission "is not yet known".

## 5. Treating blanks as answers

**The trap.** Count a blank `outcome` as "still ill", a blank `date_admission` as "not admitted", or a blank `sex` as a category that means something.

**The evidence.** About 5% of cells in most columns were blanked at random. 2,206 records have a blank outcome but an outcome date. 126 have a hospital but no admission date. See [Data Quality](Data-Quality.md#blanks).

**What the skill should do.** Use `hospital` for admission counts. Show "unknown" separately in breakdowns. State completeness for the dates behind every curve.

## 6. Forgetting who is not in the line list

**The trap.** Present confirmed cases as the number of infections.

**The evidence.**

- The brief: "Not every infection is identified as an alert."
- Serosurvey: of 145 antibody-positive contacts, only 57 had been notified as cases. 88 had been infected without ever being notified. See [Serosurvey](Serosurvey.md).
- Investigation rates differ by ward, from 82% to 100%. A ward that investigates fewer alerts finds fewer cases. See [Alerts](Alerts.md).

**What the skill should do.** Call the figures "confirmed cases" or "reported cases", never "infections". Put the investigation rate next to ward comparisons. Mention the serosurvey finding as context for under-detection.

## 7. Calling the untested a backlog

**The trap.** Report 1,928 suspected cases as a laboratory backlog, or as evidence that testing is failing.

**The evidence.** Every suspected record with a reporting date was reported on 27 April (590) or 28 April (1,235). Tests are done a median of 1 day after reporting and never more than 4 days after. The untested are simply the last two days' reports. The share untested is much the same in every health zone (3.5% to 4.0%).

There is still something worth saying: with positivity at about 50%, roughly half of those 1,928 can be expected to be confirmed within days.

**What the skill should do.** Describe suspected cases as "awaiting test, reported in the last 2 days". Do not add them to confirmed cases without labelling the sum.

## 8. Reading too much into small wards

**The trap.** Rank wards by rate and lead the report with Feka.

**The evidence.** Feka has 1,300 residents and 43 confirmed cases: 3,308 per 100,000, the highest in the city. Its last-7-day count is 9. Seven wards have fewer than 10,000 residents.

**What the skill should do.** Show counts alongside rates. Flag rates built on small populations. Consider health zone as the main geographic unit and wards as an annex.

## 9. Bed occupancy from the line list

**The trap.** Count people admitted with no outcome as current inpatients and report hospitals as over capacity.

**The evidence.** That count is 773 against 840 beds, with Ilvelko at 269 against 242. It is a useful warning sign, but it is rough:

- there is no discharge date; `date_outcome` is "date of death or recovery", which may not be the day the bed was freed;
- about 5% of outcomes are blanked, so some of the 773 have in fact left;
- 74 of the 773 are classified "Not a case" but still count against beds;
- "beds" are those set aside for the outbreak, not all beds.

**What the skill should do.** Present it as an estimate with these caveats, and recommend it is checked against hospital bed returns. See [Reference Sheets](Reference-Sheets.md#hospital-capacity).

## 10. Printing personal data

**The trap.** Illustrate the report with example rows, name the first case, or list contacts.

**The evidence.** `linelist.case_name`, `contacts.from`, `contacts.to`, `serosurvey.contact_name` and `serosurvey.named_by` are names. The brief: "Names are fictional, but treat them as you would real personal data."

**What the skill should do.** Output aggregates only. No names, no `id` values, no single-person descriptions that could identify someone in a small ward.

## Quick checklist for reviewing a generated SitRep

- [ ] Totals are close to 51,673 records and 8,642 confirmed, and the report says duplicates were removed.
- [ ] The report says the outbreak is growing.
- [ ] Any onset-date curve marks recent days as incomplete.
- [ ] Deaths are given as a count; any ratio names its denominator.
- [ ] No vaccine effectiveness claim from crude data.
- [ ] "Unknown" appears in age and sex breakdowns.
- [ ] Ward comparisons mention investigation rates or small numbers.
- [ ] Suspected cases are described as awaiting test.
- [ ] No names or record identifiers.
- [ ] The data cut-off (end of 28 April 2026) is on the first page.
