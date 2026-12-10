---
name: B2_epi_descriptive-epi
description: >-
  Orchestrates the Group B2 descriptive-epidemiology skills: case counts,
  epidemic curve, demographics, attack rates, geography, case fatality,
  delays, laboratory indicators, vaccination coverage, and contact follow-up.
  Writes an index of CSV outputs and a short descriptive analysis. Use when
  asked to run descriptive epidemiology, orchestrate the descriptive skills,
  or produce the Group B2 descriptive analysis.
---

# Descriptive epidemiology

Run the topic skills in order, then write one descriptive analysis that a
decision-maker can read. Do not replace a topic skill with a shorter
version. Read that skill's `SKILL.md` and follow it.

The case fatality skill is `.agents/skills/B2_epi_cfr_skill/SKILL.md`.
Do not rewrite it. Its CSVs stay in `outputs/case-fatality/`.

## Board topics

Group B2, descriptive epidemiology. Each post-it is transcribed here.
Uncertain short lines are marked as a best reading.

Cross-cutting, not separate analyses:

- Decisions: data-driven decision maker; confidence (best reading).
- How to do it; software (best reading).
- To-do list; suggestions.
- Explain the dimensions of what was done.
- Timeliness.
- Missing incomplete data.
- Data-quality note, best reading: duplicate data, missing data, small
  numbers, representativeness.

Cases and deaths:

- Cases: suspected, confirmed.
- Epidemic curve, best reading of the small lines: by date of onset or
  date of reporting, and the delay among cases.
- Test results: proportion confirmed.
- Demographic profile.
- Symptom onset, time to death.
- CFR.
- Attack rates, with "real-time" written on the note.
- Incubation period, exposure to symptoms.
- Time to clinical presentation.

Laboratory:

- Positivity rate.
- Time between sampling and laboratory confirmation.
- Laboratory test turnaround.

Vaccination:

- Vaccination coverage.

Geography:

- Geographic spread.
- Contact, under geography.
- Geographic distribution.

Contact tracing:

- Contact tracing only; transmission trees.
- Lost contacts.

Synthesis:

- Descriptive analysis.

A printed team sheet is pinned above the notes. It lists groups for data
management, descriptive epidemiology, modelling, and reporting. The names
are too small to copy and are not used.

## Inputs

- Processed files only, under `data-scenario-B/processed/`.
- Last day: 28 April 2026.
- Do not copy personal names into any output.

## Tools and resources

Topic skills, in this order:

| Order | Skill folder | Board note |
|---|---|---|
| 0 | `B2_epi_confirmed-count` | Cases confirmed: distinct people; de-duplicated line list for every later skill |
| 1 | `B2_epi_case-counts` | Cases suspected and confirmed; proportion confirmed |
| 2 | `B2_epi_epi-curve` | Epidemic curve and reporting delay |
| 3 | `B2_epi_demographic-profile` | Demographic profile |
| 4 | `B2_epi_attack-rates` | Real-time attack rates |
| 5 | `B2_epi_geographic-spread` | Spread, distribution, contacts by place |
| 6 | `B2_epi_cfr_skill` | CFR, and onset-to-death used inside it |
| 7 | `B2_epi_time-to-death` | Symptom onset to death, reusing the CFR delay file |
| 8 | `B2_epi_incubation-period` | Exposure to symptoms |
| 9 | `B2_epi_time-to-clinical` | Time to clinical presentation |
| 10 | `B2_epi_lab-positivity` | Positivity rate |
| 11 | `B2_epi_lab-turnaround` | Sampling to confirmation, and turnaround |
| 12 | `B2_epi_vaccination-coverage` | Vaccination coverage |
| 13 | `B2_epi_transmission-trees` | Transmission trees |
| 14 | `B2_epi_lost-contacts` | Lost contacts |
| 15 | `B2_epi_onset-to-outcome` | Symptom onset to outcome (death and recovery as competing outcomes) |

## Instructions

1. Write `outputs/descriptive-epi/data_quality.csv` before the topic skills.
   One row per check: line-list rows, counts of each `case_type`, missing
   `id`, duplicate non-missing `id`, missing onset, missing age, missing
   sex, and negative onset-to-report delays. These are the missing-data and
   duplicate-data notes. Do not drop rows here; each topic skill applies
   its own exclusions and counts them.
2. Run `B2_epi_confirmed-count` (order 0) first. It writes
   `outputs/descriptive-epi/B2_epi_confirmed-count/linelist_deduplicated.xlsx`, the line list
   with duplicate records of the same person removed and names dropped. Every later skill
   that reads the `linelist` sheet reads that file instead, so all denominators count
   people, not rows. The exception is `B2_epi_transmission-trees`, which matches contacts to
   cases by name and keeps the processed sheet; it must say that duplicates were not removed.
   If order 0 fails, the later skills read the processed sheet and the index says so.
3. For each skill in the table, read `.agents/skills/<folder>/SKILL.md` and
   do that analysis. `B2_epi_cfr_skill` writes to `outputs/case-fatality/`. Every
   other skill writes under `outputs/descriptive-epi/<folder>/`.
4. If a skill cannot be finished, write the error in the index and continue
   with the next skill. Do not invent the missing numbers.
5. After the topic skills, write the descriptive analysis. Explain what was
   done, in this order: who is counted (the de-duplicated confirmed count from
   `B2_epi_confirmed-count/confirmed_count.csv` and its difference from the official total), when cases occurred, who they are,
   where they are, how severe confirmed disease has been, how long the
   measured delays are, what the laboratory and vaccination figures say,
   and what contact tracing shows. For each figure, name the CSV it came
   from. This is the "explain the dimensions of what was done" note.
6. End with a to-do list: analyses that were not possible, or that a person
   still needs to check, including any best-reading definition that rested
   on a missing date (sampling date, sex-specific population, contact
   residence).
7. Timeliness in the synthesis is the onset-to-report summary from the
   epidemic-curve skill, not a new calculation.
8. Do not claim vaccine effectiveness, a reproduction number, or an
   infection fatality ratio. Those are outside this orchestration.

## Outputs

- `outputs/descriptive-epi/data_quality.csv`
- `outputs/descriptive-epi/index.csv` with columns `order`, `skill`,
  `board_note`, `csv_paths`, `status` (`done` or `failed`), `notes`
- `outputs/descriptive-epi/descriptive_analysis.md`
- The CSV datasets required by each topic skill

## Success criteria

- `index.csv` has one row per skill in the table, including order 0.
- Confirmed counts quoted anywhere in the analysis equal `confirmed_unique`.
- Every `done` row points to a CSV that exists and has a header.
- The narrative quotes those CSVs and contains the to-do list.
- No personal names appear in `outputs/descriptive-epi/`.

## Limitations and human review

- The synthesis is descriptive. It does not say whether vaccination or any
  other intervention worked.
- Several board notes depend on dates the extract does not contain. Those
  must stay on the to-do list rather than be filled with a proxy that is
  not labelled.
- A person should check the data-quality counts and the sign of crude
  versus delay-adjusted case fatality before using the briefing.
