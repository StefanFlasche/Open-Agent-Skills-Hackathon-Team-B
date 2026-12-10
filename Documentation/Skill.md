# Skill

How the agent skill is designed, tested and evaluated. Status: **version 1 exists** in `.agents/skills/teamb4-sitrep/`, written on 10 December 2026 after its no-skill baseline, and tested five times by an agent (`v01` to `v05`). It now also holds a dashboard and four written products, and hands them all over as tabs of one HTML page (decisions D12 and D13). To use it, read [Running the Skill](Skill/Running-the-Skill.md).

| Page | Use it for |
|---|---|
| [Running the Skill](Skill/Running-the-Skill.md) | Installing what it needs, starting the assistant, asking for a report |
| [Skill Design](Skill/Skill-Design.md) | What goes in the skill folder and in `SKILL.md` |
| [Specification](SitRep/Specification.md) | What the skill has to produce: requirements for the HTML report |
| [Testing and Evaluation](Skill/Testing-and-Evaluation.md) | The baseline, the test loop, and how we judge a run |
| [Available Skills](Skill/Available-Skills.md) | Live inventory of implemented analytical & wiki-publishing skills and how they compose |

## What an agent skill is

A skill is a folder containing a `SKILL.md` file and, optionally, scripts, reference documents and templates. The `SKILL.md` starts with a `name` and a `description`. An AI assistant reads the descriptions of the skills available to it, and when a user's request matches one, it loads that skill's instructions and follows them.

Two consequences shape everything else:

- **The description decides whether the skill is used at all.** If it does not match how people ask for a situation report, the skill never loads.
- **The instructions are read by a model, not run by a machine.** They work best when they explain what to do and why, and leave exact computation to bundled scripts.

## Where it lives

```text
Open-Agent-Skills-Hackathon-Team-B/
  .agents/skills/
    teamb4-sitrep/           our skill
      SKILL.md
      scripts/               compute the indicators, build and check the report
      assets/                the page template and the narrative template
      requirements.txt       pandas, openpyxl
    ai-hackathon-testing/    provided: runs tests in isolated worktrees
    skill-template/          provided: the expected SKILL.md sections
  data-scenario-B/           provided: raw and processed data
  Documentation/             this wiki (committed, so test runs can see it)
  .claude/skills -> ../.agents/skills    created by setup.sh, if the repository is your workspace
  runs/teamb4-sitrep/baseline, v01, v02, ...    test runs (git-ignored)
```

## The order of work

Steps 1 to 4 are done. We are at step 5.

1. Agree the skill name.
2. Run the no-skill baseline. **This is only possible while the skill folder does not exist.**
3. Read the baseline output and list what it got wrong.
4. Write version 1 of the skill to fix those things.
5. Test in a new chat, evaluate, refine, repeat.

Details: [Testing and Evaluation](Skill/Testing-and-Evaluation.md).
