# Testing and Evaluation

How we test the skill with the hackathon's `ai-hackathon-testing` harness, and how we judge the results. The harness's own `SKILL.md` is the authority on how it behaves; this page summarises it and adds what is specific to us.

[[_TOC_]]

## Before anything else

> [!IMPORTANT]
> **Done on 10 December 2026: the no-skill baseline exists** (`runs/teamb4-sitrep/baseline/`, branch `teamb4-sitrep/baseline`, built from commit `75ddb5c`), and the skill folder was created after it. For any future skill: run its baseline before creating its folder. The harness refuses to run a baseline if a skill of that name exists in the working copy, in the last commit, or in the assistant's list of skills. Once the skill exists, the only way back is to remove it (and commit the removal if it was committed).

Also do these once:

- Link the skills folder so Claude Code can see the skills. There are two ways, and you need exactly one:
  - **The repository is your workspace** (what the hackathon README assumes): run `sh setup.sh` in it. It creates `.claude/skills` pointing at `.agents/skills`.
  - **The repository is a subfolder of your workspace** (decision D7): in the parent folder, `.claude/skills` is a link to `Open-Agent-Skills-Hackathon-Team-B/.agents/skills`. This was set up on 10 December 2026 and both bundled skills appeared in the session.
  - Doing both may list every skill twice, which would confuse the harness's check that exactly one skill was triggered. Not tested.
- Agree the skill name. It fixes the run folders and branch names.

## How the harness works

> [!NOTE]
> The harness records "the repository you were started in" as its root. Starting a session from a parent folder, with the repository as a subfolder (D7), has not been tried with the harness. If a run goes wrong there, start the test chat with the repository itself as the working folder.

Each test is run in its own git worktree: a full, separate checkout of the repository on its own branch, created from the **last commit**.

| Mode | Triggered by | Folder | Branch |
|---|---|---|---|
| No-skill baseline | A prompt that asks for a "no-skill baseline" and names the skill | `runs/teamb4-sitrep/baseline/` | `teamb4-sitrep/baseline` |
| Skill test | Any other request to use the testing skill | `runs/teamb4-sitrep/v01/`, `v02/`, ... | `teamb4-sitrep/v01`, ... |

What follows from that:

- **Runs start clean.** Uncommitted files in the main checkout are ignored, apart from the skill itself.
- **The skill is snapshotted.** The current `.agents/skills/teamb4-sitrep/` is copied into the run and committed there, so each version folder records exactly the skill that produced it.
- **The data is the committed data.** The agent reads `data-scenario-B/` from the checkout.
- **Everything committed is in the run.** That now includes this wiki, in `Documentation/`. See the next section.
- **Outputs are committed on the run's branch** and stay on your computer. `runs/` is git-ignored.
- **Runs are never overwritten or deleted.** Version numbers only go up.
- **Scripts must use relative paths**, with nothing outside the run folder.
- **The harness is silent.** It does not explain itself, summarise the test or offer suggestions. What you see is what a real user would see.
- **Start each run in a new chat**, so earlier context does not leak into the test.

## The wiki is visible to test runs

> [!WARNING]
> Since 10 December 2026 the wiki is committed in `Documentation/` (decision D4). Every test run is a checkout of the last commit, so the agent being tested can open the wiki. Decide what to do about this before running the baseline.

What a run can now read:

| File | What it gives away |
|---|---|
| [Epi Snapshot](../Data/Epi-Snapshot.md), [Indicator Catalogue](../SitRep/Indicator-Catalogue.md) | The reference values we score against |
| [Data Quality](../Data/Data-Quality.md), `_tools/profile_data.py`, `_tools/profile_output.txt` | The de-duplication method and every figure it produces |
| [Analytical Pitfalls](../Data/Analytical-Pitfalls.md) | The mistakes we expect a baseline to make |
| [Specification](../SitRep/Specification.md), [Report Structure](../SitRep/Report-Structure.md), [Skill Design](Skill-Design.md) | The report we are trying to get, down to its format and layout |
| `_prototype/sitrep/` (added 10 December 2026) | Working scripts that compute every indicator and build the HTML report, and a finished report. An agent that finds these can simply run them. |

Why it matters:

- **The baseline stops being a fair reference point.** An agent that finds the wiki can copy the answers, so the skill would look less useful than it is.
- **Skill versions are affected in the same way.** A version could pass because the agent read the wiki, not because the skill told it what to do. A reviewer's checkout of the skill folder alone would not behave the same.
- **The harness assumes this cannot happen.** It says no participant scripts are passed to the tested agent.

Whether an agent would actually open `Documentation/` has not been tested. The task prompt points at `data-scenario-B`, but agents often look around a repository first.

Options, for the team to choose (open question T9):

| Option | What it involves | Trade-off |
|---|---|---|
| A. Test from a checkout without the wiki | Make a second clone of the repository at the original commit (`75ddb5c`, "Commit hackathon materials"), run `setup.sh` there, and do the baseline and all skill tests in that clone. The skill folder is developed or copied there. | Runs are clean and `main` stays as it is. Two folders to keep track of. Not tried yet. |
| B. Move the wiki off `main` | Keep the wiki on its own branch or in its own repository, and remove `Documentation/` from `main`. | Runs are clean everywhere, and it matches the rule that `main` takes skill folders only. Partly reverses D4. |
| C. Tell the agent not to read it | Add "do not read `Documentation/`" to every test prompt. | Easy, but it cannot be verified, and it changes the task wording a real user would give. |
| D. Accept it | Run as things are and record that the wiki was visible. | No work. Baseline and versions cannot be trusted as evidence of what the skill adds. |

Suggested default: A now, because it changes nothing that is already pushed, and B if the organisers say documentation does not belong on `main` (open question O6).

Whichever option is chosen, check afterwards that the run did not use the wiki: search the run folder's scripts and report for `Documentation` and for wording copied from these pages.

## The prompts

Proposed. Use the **same task wording** for the baseline and every version, so runs are comparable.

**Baseline** (run first, once):

```text
Write a situation report on the H5N12 outbreak in Kirmi City for the Ministry of Health, using the processed data in data-scenario-B. Use this as a no-skill baseline for the skill "teamb4-sitrep".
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

These criteria judge the content. Checks on the HTML file itself (one file, opens offline, readable with scripts blocked, prints cleanly) are the [acceptance checks](../SitRep/Specification.md#acceptance-checks) in the Specification.

The baseline prompt does not name a format, so the baseline will probably not produce HTML. Whether to add the format to the prompt is open decision S5 in the Specification.

The harness's template asks for three to five criteria in the skill itself. Criteria 1, 2, 4, 5 and 7 are the candidates.

## Scoring a run

Keep one row per run on this page.

| Run | Date | Skill version notes | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | Observations |
|---|---|---|---|---|---|---|---|---|---|---|---|
| baseline | 2026-12-10 | No skill. Fresh agent, checkout of `75ddb5c` (no wiki). Scored from the agent's own report and its key-figures file; **the HTML has not been opened or read by a person yet** | pass | pass | not checked | not checked | not checked | fail | not checked | not checked | 51,676 records and 8,642 confirmed after its own fuzzy de-duplication (ours: 51,672 and 8,640). Said the recent fall is reporting delay. Gave a reproduction number (about 1.35), a vaccine protection estimate (37%), projections to 12 May and an estimate of about 17,900 true cases resting on one assumption. Wrote HTML with seven PNG charts without being asked for a format. Took about 27 minutes. |
| v01 | 2026-12-10 | Skill v1 with the restyled template (D11). Fresh agent on Sonnet, checkout of `75ddb5c` plus the skill snapshot; told to read only the skill and the data, and pointed at the skill file directly, so **whether the prompt alone loads the skill was not tested**. Narrative and first screen read by the assistant; **not yet read by a person** | pass | pass | pass, by the report check (438 tagged figures match the indicators file) | pass | pass for names; `id` values cannot be searched | pass | pass, on the first screen only | pass: indicators file identical to our reference build | About 100 seconds and 54,000 tokens, against about 27 minutes for the baseline. Interactive HTML, all 11 checks pass. The check caught typed figures twice ("13 April", "under 15"); the agent reworded and rebuilt. Gaps the agent reported in the skill: it does not say which GeoJSON is the ward file; the template does not say that dates and age bands in prose count as typed figures; "for the Ministry of Health" could be the issuer or the audience (it did not set an issuer). Wording to watch: `{{C2.change}}` printed as "87% on the previous period". |
| v02 | 2026-12-10 | Skill with the first round of fixes after `v01` (`.trend` placeholder, ward-file check, typed-figure wording, issuer note). Same method and prompt as `v01`, but **on Fable, not Sonnet**, so differences are not down to the skill edits alone. Narrative read in full by the assistant and seven comparisons checked against the indicators file; **not yet read by a person** | pass | pass | pass, by the report check (481 tagged figures) | pass | pass for names; `id` values cannot be searched | pass | pass, from the highlights text | pass: indicators file identical to our reference build | About 8 minutes and 79,000 tokens, of which about 4 minutes were two calls to a reviewer tool that is not part of the skill. First build and first check passed: no typed figures this time. Used `.trend` nine times and never typed a direction. A fuller narrative than `v01` (about 2,100 words against 1,100). Gaps the agent reported: `{{V10}} days` would print "1 days"; the format of `<cut-off>` in the file name is not stated; step 6 has no stop rule; some figures in the brief's caveats have no placeholder. The first three were fixed before `v03`. |
| v03 | 2026-12-10 | Skill with the second round of fixes (`.days` placeholder, cut-off date format, one pass of the final read, list spacing). **This is the skill as committed.** Same method and prompt, on Fable, with the reviewer tool switched off. Narrative read in full by the assistant, with its weekly-trend, zone and ward claims checked against the indicators file and the weekly table; **not yet read by a person** | pass | pass | pass, by the report check (466 tagged figures) | pass | pass for names; `id` values cannot be searched | pass | pass, on the first screen | pass: indicators file identical to our reference build | About 4 minutes and 71,000 tokens. First build and first check passed; one rebuild after the final read. Used `.trend` and `.days`; set no issuer, citing the skill's note. Wording a reviewer should look at: "the deaths counted so far mostly follow from cases that began earlier" is stated without a hedge, and one sentence mentions "the brief", which is our working file, not something the reader knows. Gaps the agent reported, not yet acted on: whether number words ("one", "half") count as typed figures; some figures in the brief's caveats have no placeholder, the share of cases with no outcome above all; the zone and ward tables have no `.trend` form; the summary file says "decline" where the highlights say "fall". |
| v04 | 2026-12-10 | **First run of the one-page skill (D13):** the report is one HTML file with tabs. Standard prompt, so the default tabs: Situation report and Dashboard. Same method as `v03`, on Fable, reviewer tool off, system Python with pandas and openpyxl only. Check rerun by the assistant; only the highlights of the narrative were read by the assistant; **not yet read by a person** | pass | pass | pass, by the report check (481 tagged figures; 27 figures shared by the two tabs agree) | pass | pass for names; record ids searched for this time, none found | pass in the Situation report tab. The Dashboard tab shows illustrative two-week scenarios, which is the tension noted in D12 | pass, from the highlights text | pass: indicators file identical to our reference build | About 3 minutes 40 seconds and 87,000 tokens: the Dashboard tab added no time worth noting over `v03`. No command failed; all 12 checks passed on the first build; one planned rebuild after the final read, which changed eight sentences (an unsupported positivity comparison and an over-strong highlight among them). Problems found and fixed after the run: the data profile printed sample record ids; the dashboard data held a script-chosen issue date that was not shown; the dashboard title read "Situation Report: Situation Report"; a message claimed a chart file that was not written. Gaps reported, not yet acted on: what counts as "calculating" when ranking wards by eye; which weeks are complete differs by date basis and the brief does not say so; no singular and plural form for a count of wards; several caveat figures still have no placeholder. |
| v05 | 2026-12-10 | Same skill snapshot as `v04`, with a different prompt: "Write the **full report pack** on the H5N12 outbreak in Kirmi City for the Ministry of Health, using the processed data in data-scenario-B." On Fable, reviewer tool off, with a Python that also has matplotlib. Check rerun by the assistant; the rapid risk assessment tab was looked at as rendered; the written tabs were **not read in full by the assistant or by a person** | pass | pass | pass, by the report check (473 tagged figures) and by `check_numbers.py` on each written product | pass | pass for names; record ids searched for, none found | pass in the Situation report tab; the Dashboard scenarios as in `v04` | pass, from the highlights text | pass: indicators file identical to our reference build | About 7 and a half minutes and 152,000 tokens: about 3 minutes for the default tabs, 3 for the three written products, 1 and a half for the build, the checks and the final read. One page of 1.4 MB with five tabs. The EIS posting was left out, as the skill says when its core details are not given. No command failed. **Two tabs are marked incomplete, correctly:** the Disease Outbreak News needs a publication date, the notification date and channel, and the risk levels beyond the city; the rapid risk assessment needs its date, cited properties of the subtype, context, and the team's definitions. Nothing was invented to fill them. The agent took the country name from the project README. For a reviewer: the Disease Outbreak News says "with support from WHO and partners" and "WHO assesses the overall risk as very high", neither of which the data shows; it and the timeline give the onset date and ward of the first case; the README's totals (51,673 records, 8,642 confirmed, 122 deaths) differ from ours after de-duplication (51,672, 8,640, 120). Fixed after the run: three places where the instructions disagreed (risk scores when the user cannot be asked, dates not given, example values in the mapping reference). Gaps not yet acted on: the rapid risk assessment has blocks that neither the data nor the skill can fill and no drafting script like the Disease Outbreak News has; the style notes and the script output round percentages differently; a blank issuer leaves "Issued by:" with nothing after it in the external situation report. |
| v06 | | | | | | | | | | | |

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

**What the baseline of 10 December showed** (one run, from the agent's report): the de-duplication and decline predictions were wrong, as it handled both. The vaccine effectiveness prediction was right, and it also produced a reproduction number and projections. So the rules in `SKILL.md` that earn their place are the ones against unsupported estimates. The scripts are still needed for a different reason: the baseline's totals differ slightly from ours, and would differ again on another run.

## Evaluating beyond a single run

- **Run the same version more than once.** One good run does not show the skill is reliable. Differences between runs show where the instructions are loose.
- **Change one thing at a time** between versions, and note what changed.
- **Compare with the baseline, not with perfection.** The question for each criterion is whether the skill moved it.
- **Have someone who did not write the skill read the output.** They will see what the author no longer can.

## Submission check

Before opening the pull request:

- [ ] The skill passes from a clean clone with only `.agents/skills/teamb4-sitrep/` added.
- [ ] No absolute paths anywhere in the skill.
- [ ] Dependencies are stated and installable.
- [ ] The skill works with no network access, or says clearly what it needs.
- [ ] The pull request contains only skill folders under `.agents/skills/`.
