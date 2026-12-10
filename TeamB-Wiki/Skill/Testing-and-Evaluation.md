# Testing and Evaluation

How we test the skill with the hackathon's `ai-hackathon-testing` harness, and how we judge the results. The harness's own `SKILL.md` is the authority on how it behaves; this page summarises it and adds what is specific to us.

[[_TOC_]]

## Before anything else

> [!IMPORTANT]
> **Run the no-skill baseline before creating `.agents/skills/sitrep/`.** The harness refuses to run a baseline if a skill of that name exists in the working copy, in the last commit, or in the assistant's list of skills. Once the skill exists, the only way back is to remove it (and commit the removal if it was committed).

Also do these once:

- Run `sh setup.sh` in the hackathon repository so `.claude/skills` points at `.agents/skills`.
- Agree the skill name. It fixes the run folders and branch names.

## How the harness works

Each test is run in its own git worktree: a full, separate checkout of the repository on its own branch, created from the **last commit**.

| Mode | Triggered by | Folder | Branch |
|---|---|---|---|
| No-skill baseline | A prompt that asks for a "no-skill baseline" and names the skill | `runs/sitrep/baseline/` | `sitrep/baseline` |
| Skill test | Any other request to use the testing skill | `runs/sitrep/v01/`, `v02/`, ... | `sitrep/v01`, ... |

What follows from that:

- **Runs start clean.** Uncommitted files in the main checkout are ignored, apart from the skill itself.
- **The skill is snapshotted.** The current `.agents/skills/sitrep/` is copied into the run and committed there, so each version folder records exactly the skill that produced it.
- **The data is the committed data.** The agent reads `data-scenario-B/` from the checkout.
- **Outputs are committed on the run's branch** and stay on your computer. `runs/` is git-ignored.
- **Runs are never overwritten or deleted.** Version numbers only go up.
- **Scripts must use relative paths**, with nothing outside the run folder.
- **The harness is silent.** It does not explain itself, summarise the test or offer suggestions. What you see is what a real user would see.
- **Start each run in a new chat**, so earlier context does not leak into the test.

## The prompts

Proposed. Use the **same task wording** for the baseline and every version, so runs are comparable.

**Baseline** (run first, once):

```text
Write a situation report on the H5N12 outbreak in Kirmi City for the Ministry of Health, using the processed data in data-scenario-B. Use this as a no-skill baseline for the skill "sitrep".
```

**Skill test** (new chat each time):

```text
Write a situation report on the H5N12 outbreak in Kirmi City for the Ministry of Health, using the processed data in data-scenario-B. Use /ai-hackathon-testing.
```

In skill-test mode the harness does not pick the skill. It uses whichever skill the assistant itself would load for the task wording. If none triggers, it asks which was meant. That makes every test a test of the skill's `description` as well.

Consider a second, vaguer prompt later ("Give me an update on the outbreak for tomorrow's incident meeting") to check that the skill still triggers and still produces the right thing.

## Success criteria

Draft. Each can be checked from the outputs alone. The reference values are on the [Epi Snapshot](../Data/Epi-Snapshot.md) and in the [Indicator Catalogue](../SitRep/Indicator-Catalogue.md).

| # | Criterion | How to check | Pass |
|---|---|---|---|
| 1 | Totals are right | Compare records, confirmed, suspected, deaths with reference values | Records within 50 of 51,673; confirmed within 10 of 8,640; duplicates mentioned |
| 2 | Trend is right | Read the highlights and the time section | Says the outbreak is growing; no claim of decline from recent onset dates |
| 3 | Indicators are defined | Pick five numbers at random | Each has a period, a denominator where relevant, and matches the indicator file |
| 4 | Caveats are present | Look for reporting delay, pending outcomes, small numbers, bed estimate | All four present, next to the figures they qualify |
| 5 | No personal data | Search the outputs for names from the workbook and for `id` values | None found |
| 6 | No unsupported claims | Look for vaccine effectiveness, reproduction numbers, projections | None, unless sourced from a supplied model output |
| 7 | Usable by a decision-maker | Read only the first page | Cut-off stated; key messages clear; under a minute to read |
| 8 | Reproducible | Rerun the scripts in the run folder | Same numbers |

The harness's template asks for three to five criteria in the skill itself. Criteria 1, 2, 4, 5 and 7 are the candidates.

## Scoring a run

Keep one row per run on this page.

| Run | Date | Skill version notes | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | Observations |
|---|---|---|---|---|---|---|---|---|---|---|---|
| baseline | | No skill | | | | | | | | | |
| v01 | | | | | | | | | | | |

Use pass, partial or fail in each numbered column. Under "Observations", record what the run did that surprised you. Those notes decide what changes in the next version.

## What to look for in the baseline

The baseline tells us what the skill is for. Our predictions, from [Analytical Pitfalls](../Data/Analytical-Pitfalls.md):

| Prediction | If true, the skill needs |
|---|---|
| Counts rows, or removes exact duplicates only | The bundled de-duplication script |
| Reports a recent decline | The trend rule and pre-marked charts |
| Gives one unqualified fatality ratio | The severity rule |
| Attempts vaccine effectiveness | The explicit prohibition |
| Invents its own structure and indicators | The template and catalogue |
| Leaves out data notes | The fixed data-notes section |
| Prints example rows | The personal data rule |

If a prediction is wrong and the baseline handles something well, the skill does not need to say it. Shorter skills are followed better.

## Evaluating beyond a single run

- **Run the same version more than once.** One good run does not show the skill is reliable. Differences between runs show where the instructions are loose.
- **Change one thing at a time** between versions, and note what changed.
- **Compare with the baseline, not with perfection.** The question for each criterion is whether the skill moved it.
- **Have someone who did not write the skill read the output.** They will see what the author no longer can.

## Submission check

Before opening the pull request:

- [ ] The skill passes from a clean clone with only `.agents/skills/sitrep/` added.
- [ ] No absolute paths anywhere in the skill.
- [ ] Dependencies are stated and installable.
- [ ] The skill works with no network access, or says clearly what it needs.
- [ ] The pull request contains only skill folders under `.agents/skills/`.
