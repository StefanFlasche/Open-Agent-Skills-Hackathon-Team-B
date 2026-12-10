# Serosurvey

Sheet `serosurvey`: an antibody survey of contacts named by listed cases. 542 rows, one per participant. No blanks, no duplicates. Identical in the raw and processed files.

> [!CAUTION]
> `contact_name` and `named_by` are names. Treat as personal data. Only aggregates leave this sheet.

[[_TOC_]]

## What the survey is

From the data dictionary:

- up to 600 contacts named by listed cases;
- each bled two to four weeks after their last contact with that case;
- antibodies appear about two weeks after infection, so a positive contact was infected whether or not they were ever ill enough to be investigated;
- the test has sensitivity 87.3% and specificity 98.9%.

What we observe:

| | Value |
|---|---|
| Participants | 542 |
| Sampling dates | 25 March to 28 April 2026; half of all samples in the week of 20 April |
| Days from last contact to sample | 14 to 28, median 17 |
| Link to contacts sheet | All 542 match on `contact_name` + `named_by` |
| Wards represented | 29 of 30 (none from Vami) |

## Why it matters

The line list only contains people ill enough to raise an alert that was investigated and validated. The serosurvey is the **only window onto infections that surveillance missed**. It is what lets anyone say how much of the outbreak is unseen.

## Results

| Result | Participants | Share |
|---|---|---|
| Positive | 145 | 26.8% |
| Negative | 397 | 73.2% |

Adjusting for the test's sensitivity and specificity (Rogan-Gladen method) gives an estimated **29.8%** truly infected.

So roughly 3 in 10 named contacts of cases were infected.

### Positive contacts and notification

| | Notified as a case | Never notified | Total |
|---|---|---|---|
| Antibody positive | 57 | 88 | 145 |
| Antibody negative | 23 | 374 | 397 |
| Total | 80 | 462 | 542 |

- **Of 145 infected contacts, 57 (39%) had been notified as cases. 88 (61%) had not.** Among contacts, who are the people most likely to be watched, surveillance still found only about 4 in 10 infections.
- 23 notified cases tested antibody negative. With 87.3% sensitivity about 10 false negatives would be expected among 80 true infections, so some of the 23 need another explanation, such as being sampled before antibodies appeared.
- All 54 survey participants who were lost to follow-up, and all 9 with unknown status, tested negative. We have no explanation for this. It may be an artefact of how the scenario was built.

> [!WARNING]
> The 39% is not a city-wide detection rate. Contacts are followed more closely than the general public, so detection in the wider population is probably lower. It also has not been adjusted for the test's error rates. A proper estimate is a Domain 3 task.

### By age

| Age group | Participants | Positive | Share positive |
|---|---|---|---|
| 0 to 4 | 44 | 18 | 40.9% |
| 5 to 14 | 125 | 59 | 47.2% |
| 15 to 64 | 343 | 61 | 17.8% |
| 65 and over | 30 | 7 | 23.3% |

Children under 15 are infected at more than twice the rate of adults, the same pattern as in confirmed cases and in contacts who became cases.

### By place

| Health zone | Participants | Positive | Share positive |
|---|---|---|---|
| Lifelo | 252 | 67 | 26.6% |
| Mita | 132 | 41 | 31.1% |
| Renren | 65 | 18 | 27.7% |
| Renna | 54 | 12 | 22.2% |
| Ostan | 39 | 7 | 17.9% |

Participants are concentrated where the outbreak started: 177 are contacts of cases in Dabel and 90 in Ilvelko. Only five wards have 20 or more participants. Ward-level results are too thin to report.

### By vaccination

Vaccination dates come from the contacts sheet.

| | Participants | Positive | Share positive |
|---|---|---|---|
| Vaccinated at some point | 108 | 18 | 16.7% |
| Not vaccinated | 434 | 127 | 29.3% |

This looks like protection but is a crude comparison with the usual problems (age, place, timing of vaccination relative to exposure). We also do not know whether the antibody test reacts to vaccination ([open question Q3](../Project/Open-Questions.md)). If it did, vaccinated people would test positive more often, not less, so the direction of the result is at least not explained by that.

## Limits

| Limit | Consequence |
|---|---|
| Participants are contacts of known cases | Results describe contacts, not the city. They cannot be scaled to population prevalence. |
| 542 people, most in 3 or 4 wards | Wide uncertainty; no ward-level reporting |
| Sampled 14 to 28 days after last contact | Infections acquired later are missed; some samples may be too early |
| Test is imperfect | Adjust, or state the crude figure as crude |
| Most samples are recent | Reflects exposure in early to mid April |

## What a SitRep can take from this sheet

| Statement | Support |
|---|---|
| "About 3 in 10 contacts of cases show evidence of infection" | 26.8% crude, 29.8% adjusted |
| "Most infected contacts were never notified as cases" | 88 of 145 |
| "Infection is most common in children" | 46% positive under 15, 18% in adults |

One line in the report, with the caveat that it describes contacts, is appropriate. Anything more belongs in a technical annex or with Domain 3.
