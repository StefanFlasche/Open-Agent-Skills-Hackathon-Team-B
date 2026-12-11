<!--
NARRATIVE FOR THE SITUATION REPORT

Copy this file to the output folder and write under each heading. Keep every "## key" heading
exactly as it is: the build script places each block by its key and stops if one is empty.
Text inside comments like this one is guidance and is left out of the report.

FORMAT
- A block is plain paragraphs, or a list of "- " bullets. **bold** is allowed. Nothing else.
- Short sentences. Plain words. The reader is a decision-maker with one minute.

FIGURES
- Never type a figure. Write the placeholder from the data brief, for example {{C2}} or
  {{ward:NAME.confirmed}}, and the build script puts the figure in. This covers counts,
  percentages, rates, dates of the period, and lengths of time ({{param:period_days}} days,
  not "seven days").
- For a length of time in days use the .days form where the brief lists one, for example
  {{V10.days}}, which prints "1 day" or "4 days" correctly.
- For a change between periods use the .trend form, for example {{C2.trend}}, which prints the
  direction and the size together ("up 87%"). Do not type "up" or "down" yourself.
- Typed digits fail the check. Three things are allowed as typed text: names that contain a
  letter (such as a virus subtype), "100,000" as a rate unit, and age-group labels as the
  brief writes them.
- A date ("13 April") and an age you make up ("under 15") are typed figures too. Use {{cut_off}},
  {{period}} or {{previous_period}} for dates, the brief's age-group labels for ages, or words
  ("the latest complete week", "school-age children").
- If the figure you want is not in the brief, do not work it out. Say it in words, or leave it out.
- Compare only like with like: the period against the previous period, never a part week or an
  incomplete week against a full one.

WHAT NOT TO SAY
- Do not describe the most recent onset-date or reporting-date counts as a fall, a slowdown or a
  peak. They are incomplete and will rise.
- Do not say or imply that vaccination is working, or not working. This data cannot show it.
- Do not give a reproduction number or a projection unless the brief lists a supplied estimate.
- Do not give a fatality figure without saying, in the same paragraph, why it is uncertain.
- Do not name or describe an individual. Do not single out a group that could be identified.
- Do not write instructions. Actions are suggestions for the incident team to consider.

"SHOWS" AND "MEANS"
- "shows" blocks: what the data says, with placeholders. No interpretation.
- "means" blocks: what it may mean, in careful words (may, suggests, is consistent with), and
  what the data cannot tell us.
-->

## highlights

<!-- Write this block LAST. Four to six bullets, each starting with a bold sentence that carries
the message. Cover, where the data supports it: the trend; where; who; pressure on hospitals;
the response; and one bullet saying the most recent figures are incomplete and do not show a fall.
Every claim here must also appear in a section below. -->

## time.shows

<!-- Period against previous period for confirmed cases and for validated alerts (the timeliest
signal). Test positivity. How many confirmed cases have no onset date. Read the week-by-week
table before describing a trend, and say "complete weeks" if that is what you mean. -->

## time.means

<!-- Is transmission rising, steady or falling, judged from complete periods only? Explain that the
low bars at the right of the curves are reports and tests still to come. The doubling time may be
cited as descriptive. -->

## place.shows

<!-- How many wards are affected. Which wards and health zones have the most cases and the highest
rates. Note any ward whose rate rests on a small population. -->

## place.means

<!-- Could low rates reflect weak detection? Compare with the share of alerts investigated.
Do not explain differences the data cannot explain. -->

## person.shows

<!-- Age groups by rate, not by count alone. Sex. How many records lack age or sex. -->

## person.means

<!-- What the age pattern may suggest for the response, and what the data cannot show
(for example, where people were infected). -->

## severity.shows

<!-- Deaths and admissions: cumulative, period, previous period. Both fatality figures together, with
the reason neither is reliable alone. Estimated patients in hospital against outbreak beds, stated
as an estimate. -->

## severity.means

<!-- Deaths lag behind cases. Where is bed pressure greatest? What needs confirming against bed
returns before anyone acts on it? -->

## surveillance.shows

<!-- Share of alerts investigated and validated. Wards under the investigation threshold. Time from
onset to reporting and from reporting to test. Suspected cases awaiting a test. -->

## surveillance.means

<!-- Is testing keeping pace? Where might cases be missed? -->

## vaccination.shows

<!-- Doses given, cumulative and in the period. Doses per day. Coverage, city-wide and the range
across wards. State the assumption behind coverage. -->

## vaccination.means

<!-- Time to cover the population at the current rate. Wards that combine high rates and low
coverage. Say plainly that this report does not assess whether the vaccine is reducing
transmission. -->

## contacts.shows

<!-- Contacts listed, per confirmed case, under active follow-up, lost to follow-up, became cases. -->

## contacts.means

<!-- Is contact listing keeping up with cases? What the survey of contacts suggests about
infections that were never notified, and its limits (contacts only, not the whole city). -->

## outlook

<!-- Say whether model estimates were supplied. If none were, say so and give none. What can be
said from descriptive data alone. -->

## actions

<!-- Three to six bullets, each starting with a bold topic. Each is a suggestion tied to a figure
in the report ("Consider...", "Confirm...", "Review..."). No orders, no new figures. -->
