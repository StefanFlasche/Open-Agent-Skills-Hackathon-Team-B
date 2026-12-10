# Hackathon Brief

A structured summary of the hackathon repository's `README.md` and its two bundled skills. The README is the authority; if this page and the README disagree, the README wins and this page needs fixing.

[[_TOC_]]

## The event

*Reusable AI for Pandemic and Epidemic Intelligence: An Open Agent Skills Hackathon.* Teams build, test and evaluate **agent skills**: reusable instruction packages that an AI coding assistant loads to do a task well. We are Team B, working on Scenario B.

## Scenario B: pandemic influenza A(H5N12) in Kirmi City

| Item | Detail |
|---|---|
| Country and authority | Ostloora, Ministry of Health |
| Place | Kirmi City: population about 858,000, 30 wards (grouped into 5 health zones) |
| Disease | Pandemic influenza A(H5N12) |
| Presentation | Influenza-like illness: fever with cough or sore throat. Viral pneumonia and respiratory failure in a minority. |
| First known case | Symptom onset 6 March 2026, in Dabel ward |
| Intervention | Reactive vaccination from 24 March 2026, in wards with notified cases, limited by daily vaccine supply. Its effect on transmission is not yet known. |
| Data extract | Taken on the morning of 29 April 2026. Contains every investigated and validated alert up to the end of 28 April 2026. |
| Headline counts in the brief | 51,673 records: 8,642 confirmed, 41,103 ruled out, 1,928 still suspected. 122 deaths among alerts not ruled out. |

All place names and personal names are fictional. Coordinates do not correspond to any real place.

## How surveillance works in the scenario

This pipeline explains why the data looks the way it does, so it is worth knowing by heart.

::: mermaid
graph TD
  A[Infection] -->|not all are detected| B[Alert]
  O[Other illness with similar symptoms] --> B
  B -->|not all investigated, varies by ward| C[Investigated]
  C -->|most other illnesses fail| D[Validated = line list record]
  D -->|as lab capacity allows| E[Tested]
  D -->|until tested| S[Suspected case]
  E -->|positive| F[Confirmed case]
  E -->|negative| G[Not a case]
:::

In the brief's words:

- Not every infection is identified as an alert, and other illnesses with similar symptoms can also raise alerts.
- Not every alert is investigated, and how many are differs between wards.
- Investigated alerts are validated, which most other illnesses do not pass.
- Validated alerts are tested as far as each area's laboratory capacity allows.
- Tested and positive is a **Confirmed case**. Tested and negative is **Not a case**. Until a test is done the record is a **Suspected case**.

What we see in the data differs from this in one respect: validation removes only about 42% of investigated alerts, and 80% of line list records end up as "Not a case". See [Alerts](../Data/Alerts.md).

## The four domains

| Domain | Responsibility | Which file to use |
|---|---|---|
| 1. Data management | Process and store the data so downstream analyses can depend on it. Keep a clear record of what was changed and what could not be resolved. | Raw workbook |
| 2. Descriptive epidemiology | Describe the outbreak by time, place and person. Evaluate surveillance performance, including timeliness and completeness of detection and reporting. | Processed workbook |
| 3. Infectious disease modelling | Estimate transmission and severity, project the trajectory over the coming weeks, assess whether the intervention is working. | Processed workbook |
| **4. Reporting and visualisation** | **Communicate the findings in one or more formats that support decision-makers.** | **Processed workbook** |

**Our skill is in Domain 4.** The overall aim stated for every domain is to help decision-makers act on evidence as the situation evolves.

## Data provided

Two Excel workbooks with the same sheets and the same number of rows, plus two boundary files in each folder.

| File | What it is |
|---|---|
| `raw/outbreak_data_2026-04-29.xlsx` | Raw export with errors and inconsistencies. Only Domain 1 should use it. |
| `processed/outbreak_data_processed_2026-04-29.xlsx` | Standard column names and correct values, **with blanks in the same cells as the raw file**. Domains 2 to 4 use this. |
| `areas.geojson` | Boundary of each ward, with population, area in km² and health zone. |
| `health_zones.geojson` | Boundary of each health zone, with population and area in km². |

The brief adds: "Expect every file to need checking before analysis." That includes the processed file. It still has duplicates and blanks, see [Data Quality](../Data/Data-Quality.md).

**No parameter estimates are provided.** Delays must be estimated from the data, and any value taken from the literature must state its source.

## Rules for building and submitting

- Skills are written in `.agents/skills/{skill-name}/SKILL.md` in the hackathon repository.
- Run `sh setup.sh` once after cloning. It links `.claude/skills` to `.agents/skills` so Claude Code sees the same skills as other assistants. **This has not been run in our clone yet.**
- `runs/` and `.claude/` are git-ignored. Test runs stay on your own computer.
- **Submission is a pull request against `main` that contains only our skill folders under `.agents/skills/`.** No `runs/`, no other local files. The CSO reviews and merges.

The last rule matters for our design: anything the skill needs must either be inside the skill folder or be reachable from it, such as a deployed MCP server. See [Architecture](../Architecture.md).

## The development loop

The repository ships a skill, `ai-hackathon-testing`, that runs each test in an isolated git worktree. The intended loop:

| # | Step | Example |
|---|---|---|
| 1 | Pick a skill name | `epi-curve` |
| 2 | Run a no-skill baseline with a basic prompt | `Generate an epidemic curve from onset dates. Use this as a no-skill baseline for the skill "epi-curve".` |
| 3 | Inspect the baseline | `runs/epi-curve/baseline/` |
| 4 | Write the first version of the skill | `.agents/skills/epi-curve/SKILL.md` |
| 5 | In a new chat, run the task with the skill | `Generate an epidemic curve from onset dates. Use /ai-hackathon-testing.` |
| 6 | Evaluate against success criteria | `runs/epi-curve/v01/` |
| 7 to 9 | Refine the skill, run again in a new chat, evaluate | `runs/epi-curve/v02/` |

How this applies to us, and the traps in it, are on [Testing and Evaluation](../Skill/Testing-and-Evaluation.md).

## The skill template

The repository's `skill-template` gives the expected sections of a `SKILL.md`:

| Section | Content |
|---|---|
| Front matter | `name` and `description` (the description is what makes an assistant choose the skill) |
| Inputs | Required files and columns, optional inputs |
| Tools and resources | Packages, bundled scripts, reference files, data connections |
| Instructions | Numbered steps, with reasons where not obvious, and when to stop and tell the user |
| Outputs | What is produced, its format and location, and what must be reported with it |
| Success criteria | Three to five checks that can be made from the outputs |
| Limitations and human review | Known limits, and what a person must check before the output is used |
