# Roadmap

Ordered list of what to do next. Written 10 December 2026. Reorder freely; keep the "Done" list honest.

## Done

- [x] Read the brief and both bundled skills. Summary: [Hackathon Brief](Hackathon-Brief.md).
- [x] Profile every sheet and both boundary files. Results: [Data](../Data.md).
- [x] Find a de-duplication rule that reproduces the brief's record count to within 1. Details: [Data Quality](../Data/Data-Quality.md).
- [x] Set up this wiki and its viewer.
- [x] Move the wiki into the hackathon repository as `Documentation/` (D4).
- [x] Draft the SitRep structure, indicator definitions, skill design and architecture for review.

## Next: before any skill is written

1. **Agree the skill name.** Proposed: `sitrep`. The name fixes the folder, the test run folders and the branch names.
2. **Run `sh setup.sh`** in the hackathon repository so Claude Code can see skills.
3. **Decide how to keep the wiki out of the baseline.** The wiki is committed, so a test run can read our reference figures and de-duplication method. Options: [Testing and Evaluation](../Skill/Testing-and-Evaluation.md#the-wiki-is-visible-to-test-runs).
4. **Run the no-skill baseline.** It can only be run while no skill of that name exists, so it has to come before any skill is written. Prompt and procedure: [Testing and Evaluation](../Skill/Testing-and-Evaluation.md).
5. **Review the baseline output against the draft success criteria** in [Goals and Scope](Goals-and-Scope.md). Record what it got wrong; that list is the skill's job description.

## Then: build

6. **Settle the open questions that block design**: output format, reporting period, whether the skill needs the MCP server to function. See [Open Questions](Open-Questions.md).
7. **Write `sitrep` v1** following [Skill Design](../Skill/Skill-Design.md), starting with the parts the baseline got wrong.
8. **Build the data preparation step** that turns the processed workbook into de-duplicated aggregates with no personal data.
9. **Build the MCP server** on a Cloudflare Worker serving those aggregates. See [MCP Server](../Architecture/MCP-Server.md).
10. **Test, evaluate, refine**: v01, v02, ... each in a new chat, each compared with the baseline and the previous version.

## Finally: submit

11. Check the skill works from a clean checkout with only the skill folder added.
12. Open a pull request against `main` containing only `.agents/skills/sitrep/` (and any other skill folders we add).

## Parked ideas

- Charts in the wiki (epidemic curve, ward map) once we have chart code to reuse from the skill.
- A second, shorter output: a one-page brief or a message-sized summary.
- A companion skill that checks a finished SitRep against the indicator catalogue.
