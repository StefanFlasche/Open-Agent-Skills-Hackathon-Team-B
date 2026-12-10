# Decision Log

One row per decision. Newest at the top of each table. "Proposed" entries are working assumptions that were made to get the wiki started; they become decisions when the team agrees, or get replaced.

## Decided

| # | Date | Decision | Reason | Decided by |
|---|---|---|---|---|
| D12 | 2026-12-10 | `teamb4-sitrep` stays one skill and now also holds the other report products from the ReportVariations examples: an interactive dashboard with area filters, a static sitrep, a Disease Outbreak News, a rapid risk assessment and an EIS posting, plus a work-folder pipeline for raw data (mapping, staged de-duplication, data-quality report, figures, actions, WHO risk scales). The default product is unchanged. Routing is in `SKILL.md`; the extra steps are in `references/workflows.md`. matplotlib is allowed (amends PORT-5) for the figures of the Markdown products. | One skill is easier to install and test than eleven separate ones; the scripts were ported from a draft with one skill per artifact. Known tension: the dashboard's qualitative scenarios sit close to the no-projection rule and need human review. | Team |
| D11 | 2026-12-10 | The report uses one house style, held in the `<style>` block of `assets/report-template.html`: neutral greys, a single orange accent (`#EC6122`) for page furniture, cards on an 8px spacing rhythm, small capital labels for table headers and controls. No brand name, logo or font file is in the skill. | Team request for agency-standard styling. Limits we kept: nothing is loaded from outside, so the font is `Inter` where installed and the system font otherwise; the accent is not used for body text (it fails contrast on white, so links and the button use the darker `#BD4E1B`); the blue case colours and map scale are unchanged. The alerts chart takes the accent orange. Only styles changed: the built page is identical apart from the style block, and all 11 checks pass. | Team |
| D10 | 2026-12-10 | Test runs are based on the original hackathon commit `75ddb5c`, not on the last commit. The no-skill baseline was created this way. | The last commit holds the wiki, with our reference figures and methods; `75ddb5c` is the clean state the harness assumes. This departs from the harness's wording ("current commit"). Closes open question T9 for the baseline; skill tests need the same base. | [Testing and Evaluation](../Skill/Testing-and-Evaluation.md) |
| D9 | 2026-12-10 | The skill is `teamb4-sitrep`, in `.agents/skills/teamb4-sitrep/SKILL.md`. Replaces proposal P2 and closes open question T11. | A skill file must be named `SKILL.md` in a folder directly under `.agents/skills/`; the folder name carries the team and the product. | Team |
| D8 | 2026-12-10 | The skill must work in Claude in VS Code and in the Claude desktop app. | Team requirement; reason not recorded. What it means for the skill: [Specification](../SitRep/Specification.md#where-the-skill-has-to-run). | Team |
| D7 | 2026-12-10 | For a workspace that has the hackathon repository as a subfolder, link the skills in the parent folder: `.claude/skills` there points to the repository's `.agents/skills`. This is used in place of running `setup.sh` inside the repository. | Team choice; reason not recorded. | Team |
| D6 | 2026-12-10 | Work on the branch `TeamB4` from now on, not on `main`. | Team choice; reason not recorded. | Team |
| D5 | 2026-12-10 | The SitRep skill generates an interactive, self-contained HTML file. Stated as the preferred option ("ideally"), with other suggestions invited. Requirements: [Specification](../SitRep/Specification.md). | Team preference; reason not recorded. | Team |
| D4 | 2026-12-10 | Move the wiki into the hackathon repository as `Documentation/` and commit it to `main`. This replaces the location in D3. | Team choice; reason not recorded. Consequence: test runs can now see the wiki, see [Testing and Evaluation](../Skill/Testing-and-Evaluation.md#the-wiki-is-visible-to-test-runs). | Team |
| D3 | 2026-12-10 | Keep a living wiki in `TeamB-Wiki/`, as a DevOps-style markdown wiki with a simple local viewer. | One place for what the team knows and has decided, readable without special tools. | Team |
| D2 | 2026-12-10 | Host the MCP server that supports the skill on a Cloudflare Worker. | Team choice. | Team |
| D1 | 2026-12-10 | Our skill is a reporting skill (Domain 4). The working idea is that it produces a SitRep. | Hackathon assignment; SitRep is the standard product for communicating an outbreak to decision-makers. | Team |

## Proposed, awaiting team agreement

| # | Date | Proposal | Reason | Affects |
|---|---|---|---|---|
| P8 | 2026-12-10 | The skill must work without the MCP server, using scripts bundled in the skill folder. The MCP server is an accelerator, not a dependency. | The pull request may contain only skill folders, test runs start from a clean checkout, and reviewers may not have network access to our Worker. | [Architecture](../Architecture.md) |
| P7 | 2026-12-10 | The MCP server serves aggregates only. No names, no record identifiers, no row-level data. | The brief says to treat names as real personal data, and a Worker is a public endpoint. | [MCP Server](../Architecture/MCP-Server.md) |
| P6 | 2026-12-10 | Use `createMcpHandler` from the Cloudflare Agents SDK (stateless, Streamable HTTP at `/mcp`). | It is what Cloudflare's current guide and templates use. The older `McpAgent` API is marked deprecated. | [MCP Server](../Architecture/MCP-Server.md) |
| P5 | 2026-12-10 | Report recent trends by **reporting date** and by **alert date**, and mark the last 7 days of any onset-date curve as incomplete. | Onset-date counts for recent days are incomplete and look like a decline. | [Analytical Pitfalls](../Data/Analytical-Pitfalls.md) |
| P4 | 2026-12-10 | De-duplicate the line list with the staged rule on [Data Quality](../Data/Data-Quality.md) before computing anything. | It gives 51,672 records against the brief's 51,673. Exact-row de-duplication leaves about 800 duplicates in. | All indicators |
| P3 | 2026-12-10 | Weeks are ISO weeks, Monday to Sunday. The extract covers ISO week 10 (from 2 March) to the first two days of week 18. | Standard for epidemiological reporting; the data starts on a Monday. | [Indicator Catalogue](../SitRep/Indicator-Catalogue.md) |
| P2 | 2026-12-10 | Skill name: `sitrep`. **Superseded by D9** (`teamb4-sitrep`). | Short, and it is the word a user would type. | [Skill Design](../Skill/Skill-Design.md) |
| P1 | 2026-12-10 | Wiki follows Azure DevOps wiki conventions: hyphenated file names, `.order` files, parent page plus same-named folder. | "DevOps style" was the request; these conventions also render acceptably elsewhere. | [Wiki Guide](../Wiki-Guide.md) |

## How to add an entry

Add a row with the next number, the date, the decision in one sentence, the reason in one sentence, and who decided. If a decision replaces an earlier one, say so in the new row and strike through the old one rather than deleting it.
