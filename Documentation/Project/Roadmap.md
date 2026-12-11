# Roadmap

Ordered list of what to do next. Written 10 December 2026. Reorder freely; keep the "Done" list honest.

## Done

- [x] Read the brief and both bundled skills. Summary: [Hackathon Brief](Hackathon-Brief.md).
- [x] Profile every sheet and both boundary files. Results: [Data](../Data.md).
- [x] Find a de-duplication rule that reproduces the brief's record count to within 1. Details: [Data Quality](../Data/Data-Quality.md).
- [x] Set up this wiki and its viewer.
- [x] Move the wiki into the hackathon repository as `Documentation/` (D4).
- [x] Create branch `TeamB4` and switch work to it (D6).
- [x] Draft the output [Specification](../SitRep/Specification.md): interactive, self-contained HTML (D5).
- [x] Build a throwaway HTML prototype with real figures, in `_prototype/sitrep/`. Results: [Prototype findings](../SitRep/Specification.md#prototype-findings).
- [x] Draft the SitRep structure, indicator definitions, skill design and architecture for review.

## Next: before any skill is written

1. **Agree the skill name.** Done: `teamb4-sitrep` (D9).
2. **Link the skills folder** so Claude Code can see skills. Done on 10 December for the workspace that has the repository as a subfolder (D7). Anyone who opens the repository itself as their workspace runs `sh setup.sh` instead. See [Testing and Evaluation](../Skill/Testing-and-Evaluation.md#before-anything-else).
3. **Decide how to keep the wiki out of the baseline.** Done for the baseline: it was built from the original commit (D10). Still open for skill tests (T9). The wiki is committed, so a test run can read our reference figures and de-duplication method. Options: [Testing and Evaluation](../Skill/Testing-and-Evaluation.md#the-wiki-is-visible-to-test-runs).
4. **Run the no-skill baseline.** Done on 10 December 2026: `runs/teamb4-sitrep/baseline/`. It can only be run while no skill of that name exists, so it has to come before any skill is written. Prompt and procedure: [Testing and Evaluation](../Skill/Testing-and-Evaluation.md).
5. **Review the baseline output against the draft success criteria** (first notes are on the Testing page; a person still has to open and read the baseline report) in [Goals and Scope](Goals-and-Scope.md). Record what it got wrong; that list is the skill's job description.

## Then: build

6. **Review the [Specification](../SitRep/Specification.md)** and settle its open decisions (S1 to S7). Open the prototype report first: it shows what the requirements mean in practice.
7. **Settle the other open questions that block design**: reporting period, whether the skill needs the MCP server to function. See [Open Questions](Open-Questions.md).
8. **Write `teamb4-sitrep` v1.** Done on 10 December 2026: `.agents/skills/teamb4-sitrep/`. The scripts pass their checks from a clean checkout. Tested by an agent three times on 10 December 2026 (`v01` to `v03`), with two rounds of small fixes between them: all checks pass each time, see [Testing and Evaluation](../Skill/Testing-and-Evaluation.md#scoring-a-run). On the same day the other report products were added to the skill (D12) and the output became one HTML page with tabs (D13), tested by an agent in `v04` (default tabs) and `v05` (full pack).
9. **Build the data preparation step** that turns the processed workbook into de-duplicated aggregates with no personal data.
10. **Build the MCP server** on a Cloudflare Worker serving those aggregates. See [MCP Server](../Architecture/MCP-Server.md).
11. **Test, evaluate, refine**: v01, v02, ... each in a new chat, each compared with the baseline and the previous version.

## Finally: submit

12. Check the skill works from a clean checkout with only the skill folder added.
13. Open a pull request against `main` containing only `.agents/skills/teamb4-sitrep/` (and any other skill folders we add).

## Parked ideas

- Charts in the wiki (epidemic curve, ward map) once we have chart code to reuse from the skill.
- A one-page brief for senior readers. (A message-sized text summary is now in the Specification.)
- A companion skill that checks a finished SitRep against the indicator catalogue.
