# Vaccinations

Sheet `vaccinations`: doses given in each ward on each day, from the vaccination register. 1,080 rows = 30 wards × 36 days (24 March to 28 April 2026). No blanks, no duplicates.

Vaccination is also recorded per person in the line list (`vaccination_status`, `date_vaccination`) and in the contacts sheet (`date_vaccination`).

[[_TOC_]]

## Key facts

| | Value |
|---|---|
| Campaign start | 24 March 2026 |
| Doses given to 28 April | 154,440 |
| Doses per day | **Exactly 4,290, every day** |
| Share of population given a dose | 18.0% (assuming one dose per person) |
| Wards vaccinating on day 1 | 6: Dabel, Ilvelko, Ostsa, Sakari, Barko, Kopolko |
| All 30 wards vaccinating from | 7 April |

The daily total never varies. Supply is the binding limit, as the brief says ("limited by daily vaccine supply"). What changes is how the 4,290 doses are shared between wards.

At this rate, giving one dose to the remaining 82% of the population would take about 164 more days.

## Roll-out

The campaign is reactive: a ward starts receiving doses once it has notified cases.

| Date | Wards vaccinating |
|---|---|
| 24 March | 6 |
| 26 March | 9 |
| 28 March | 11 |
| 30 March | 18 |
| 1 April | 20 |
| 4 April | 24 |
| 5 April | 26 |
| 7 April onwards | 30 |

In most wards the first doses arrive on or within a few days of the first confirmed case being reported. In a few (Dukir, Marte, Velbelfe, Vami, Koli) vaccination started 6 to 13 days **before** the first confirmed case was reported, so the trigger is not simply "first confirmed case".

## Coverage by ward

Doses as a share of ward population, to 28 April.

| Ward | Health zone | Doses | First doses | Coverage |
|---|---|---|---|---|
| Dabel | Lifelo | 12,159 | 24 Mar | 22.9% |
| Ilvelko | Mita | 19,042 | 24 Mar | 22.7% |
| Ostsa | Lifelo | 8,811 | 24 Mar | 22.7% |
| Sakari | Mita | 3,495 | 24 Mar | 22.7% |
| Barko | Mita | 6,856 | 24 Mar | 22.6% |
| Kopolko | Renren | 14,310 | 24 Mar | 22.5% |
| Lilo | Lifelo | 2,970 | 25 Mar | 21.4% |
| Lira | Renna | 10,975 | 25 Mar | 21.1% |
| Tabar | Ostan | 6,315 | 26 Mar | 19.9% |
| Vakir | Renna | 6,244 | 28 Mar | 18.0% |
| Dukir | Renren | 5,685 | 28 Mar | 17.5% |
| Feka | Lifelo | 207 | 30 Mar | 15.9% |
| Feostfe | Ostan | 8,762 | 30 Mar | 15.8% |
| Velbelfe | Ostan | 4,551 | 30 Mar | 15.7% |
| Anrentor | Mita | 6,183 | 30 Mar | 15.7% |
| Renlo | Renna | 1,556 | 30 Mar | 15.7% |
| Sanos | Renna | 3,795 | 30 Mar | 15.5% |
| Marte | Renren | 3,046 | 30 Mar | 15.4% |
| Vami | Mita | 1,327 | 1 Apr | 15.1% |
| Umanve | Renren | 4,418 | 1 Apr | 14.6% |
| Mimo | Lifelo | 9,567 | 2 Apr | 13.7% |
| Nosbelli | Renna | 998 | 4 Apr | 13.0% |
| Koli | Mita | 875 | 4 Apr | 12.9% |
| Torve | Lifelo | 941 | 5 Apr | 12.7% |
| Pollitor | Renren | 1,455 | 4 Apr | 12.5% |
| Veil | Ostan | 4,141 | 5 Apr | 12.3% |
| Zenmisa | Renren | 1,183 | 7 Apr | 11.2% |
| Feumlo | Ostan | 2,727 | 7 Apr | 11.1% |
| Dateri | Ostan | 1,222 | 7 Apr | 10.8% |
| Nosmi | Renna | 624 | 7 Apr | 10.4% |

| Health zone | Doses | Coverage |
|---|---|---|
| Mita | 37,778 | 20.5% |
| Lifelo | 34,655 | 18.8% |
| Renna | 24,192 | 17.9% |
| Renren | 30,097 | 17.9% |
| Ostan | 27,718 | 14.9% |

**Coverage tracks start date almost exactly.** Wards that started on the same day have nearly the same coverage, which means doses are shared between active wards in proportion to population. A ward's coverage is essentially a function of how early it reported cases.

Two wards stand out against their case rates: **Nosmi** and **Renlo** have among the highest case rates in the city (1,683 and 1,657 per 100,000) but started late and have 10.4% and 15.7% coverage.

## What the sheet does not tell us

| Missing | Why it matters |
|---|---|
| Age of people vaccinated | Children have the highest case rates. We cannot tell whether doses are reaching them. |
| Number of doses per person | We assume one. If the schedule is two doses, coverage is overstated. |
| Stock and supply forecast | We cannot say whether 4,290 a day will continue. |
| Target population and eligibility | Coverage is computed against the whole population for lack of anything better. |

## Vaccination in the other sheets

| Sheet | Vaccinated | Note |
|---|---|---|
| Line list | 8,148 records (17.1% of those with a known status) | Status is "at any time before the extract"; 64% of those with both dates were vaccinated after onset |
| Contacts | 1,354 contacts (21.3%) | Date only; no status column. A blank date is taken to mean not vaccinated. |
| Serosurvey (via contacts) | 108 participants | See [Serosurvey](Serosurvey.md) |

## Is the campaign working?

The data cannot answer this by simple comparison, and the skill should not try. The reasons are in [pitfall 4](Analytical-Pitfalls.md#4-vaccine-effectiveness-from-a-crude-comparison). What can be said descriptively:

- 18% of the population has had a dose after 5 weeks.
- Case numbers were still doubling about every 6 days in late April.
- Among contacts, 6.2% of those vaccinated before their first contact with a case became cases, against 9.6% of the others. This is a crude comparison and is confounded by age and place, but it points the expected way.

Assessing the intervention properly is a Domain 3 task.

## What a SitRep can take from this sheet

| Indicator | Definition |
|---|---|
| Doses given, cumulative and in period | Sum of `doses` |
| Coverage | Cumulative doses ÷ population, by ward and zone |
| Wards with high incidence and low coverage | Cross-reference with the ward case table |
| Time to full coverage at current supply | Remaining population ÷ 4,290 |
