# SitRep

What the Situation Report contains, what form it takes and how each number in it is defined. Status: **Proposed**, for team review. The output format is the team's stated preference: an interactive, self-contained HTML file (decision D5).

| Page | Use it for |
|---|---|
| [Specification](SitRep/Specification.md) | Numbered requirements for the output: one interactive, self-contained HTML file. Start here to review or change what we build |
| [Report Structure](SitRep/Report-Structure.md) | Sections of the report, what each says, and where its data comes from |
| [Indicator Catalogue](SitRep/Indicator-Catalogue.md) | Definition, formula, source and caveat for every indicator |

## What a SitRep is

A Situation Report is a short, regular, structured summary of an emergency, written for people who have to make decisions about it. Health ministries and WHO issue them daily or weekly during outbreaks. A reader should be able to tell, in a minute or two:

1. what the situation is now;
2. how it has changed since the last report;
3. where the problems are;
4. what is being done and what needs deciding.

Three properties make a SitRep useful, and they are what our skill has to deliver.

| Property | What it means in practice |
|---|---|
| **Consistent** | Same sections, same indicators, same definitions every time, so reports can be compared |
| **Honest** | Data cut-off stated; incomplete data marked; caveats next to the numbers they apply to |
| **Actionable** | Highlights first; problems named by place; gaps and recommended actions stated |

## Design principles for ours

- **One page of highlights and headline figures, then detail.** The first page must stand alone.
- **Counts before rates, rates before ratios.** Simple measures are harder to get wrong and easier to act on.
- **Every figure has a period and a denominator.** "4,376 confirmed cases reported 22 to 28 April", not "4,376 new cases".
- **Trend statements come from data that is complete.** Reporting date and alert date, not recent onset dates.
- **Interpretation is separated from observation.** What the data shows; then what it may mean; then what to do.
- **No personal data.** Aggregates only.
- **A person reviews it before it goes out.** The report ends with what needs human checking.

## What this SitRep would say today

To make the target concrete, this is the gist of a SitRep for the data we have, using figures from the [Epi Snapshot](Data/Epi-Snapshot.md). It is an illustration of content, not a template.

> **Kirmi City H5N12, data to 28 April 2026**
>
> - The outbreak is growing quickly. 4,376 confirmed cases were reported in the last 7 days, up from 2,338 in the 7 days before. Cumulative: 8,640 confirmed, 1,928 awaiting test, 120 deaths.
> - All 30 wards are affected. Dabel and Ilvelko account for over a third of confirmed cases. Lifelo zone has the highest rate.
> - Children under 15 are 55% of confirmed cases. Under-fives and over-65s are most often admitted and most often die.
> - Hospital pressure is acute: an estimated 773 patients against 840 outbreak beds, with the referral hospital over capacity. This estimate needs checking against bed returns.
> - Vaccination is supply-limited at 4,290 doses a day; 18% of the population has had a dose. Nosmi and Renlo combine high case rates with below-average coverage.
> - Surveillance is investigating 93% of alerts, but five wards miss about one in six. Contact tracing lists fewer than one contact per case.
> - Recent onset-date figures are incomplete and should not be read as a decline.
