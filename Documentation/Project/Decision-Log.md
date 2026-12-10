# Decision Log

One row per decision. Newest at the top of each table. "Proposed" entries are working assumptions that were made to get the wiki started; they become decisions when the team agrees, or get replaced.

## Decided

| # | Date | Decision | Reason | Decided by |
|---|---|---|---|---|
| D8 | 2026-12-10 | Extraction runs are logged in [Wiki Guide](../Wiki-Guide.md#data-extraction-log): a how-to section, and a log with one subsection per run titled with the run name and its findings as bullet points. | One place to see what each extraction found, next to the instructions for running it. | Team |
| D7 | 2026-12-10 | A problem in one sheet or file never stops the extraction step. The rest is extracted, and the problem goes into an advisory (`_extraction_advisory.md`). | A pipeline should deliver what it can and say clearly what it could not. | Team |
| D6 | 2026-12-10 | The `data-extraction-skill` is language-agnostic: it ships a specification, and the assistant writes the script in R or Python into `scripts/` at the project root. `scripts/` is git-ignored for the hackathon. | Team members work in both languages. The pull request takes skill folders only. | Team |
| D5 | 2026-12-10 | Domain 1's first pipeline step is the `data-extraction-skill`: each sheet of the raw workbook becomes `raw/extracted_files/<file name>/<sheet name>.csv`, values as stored, with the format checked first and each run compared with the previous one. | Later steps need plain files, and a changed export (dropped or added sheets) has to be caught before it reaches them. | Team |
| D4 | 2026-12-10 | Move the wiki into the hackathon repository as `Documentation/` and commit it to `main`. This replaces the location in D3. | Team choice; reason not recorded. Consequence: test runs can now see the wiki, see [Testing and Evaluation](../Skill/Testing-and-Evaluation.md#the-wiki-is-visible-to-test-runs). | Team |
| D3 | 2026-12-10 | Keep a living wiki in `TeamB-Wiki/`, as a DevOps-style markdown wiki with a simple local viewer. | One place for what the team knows and has decided, readable without special tools. | Team |
| D2 | 2026-12-10 | Host the MCP server that supports the skill on a Cloudflare Worker. | Team choice. | Team |
| D1 | 2026-12-10 | Our skill is a reporting skill (Domain 4). The working idea is that it produces a SitRep. | Hackathon assignment; SitRep is the standard product for communicating an outbreak to decision-makers. | Team |

## Proposed, awaiting team agreement

| # | Date | Proposal | Reason | Affects |
|---|---|---|---|---|
| P11 | 2026-12-10 | Extracted CSVs are redacted by the `pii-redaction` skill before any other step reads them. Country, province, district, health zone, ward and facility names are not personal data and are kept. Names, personal addresses, phone numbers, e-mail addresses, ID numbers and record identifiers are replaced with keyed pseudonyms. The originals go into an encrypted vault in each dataset folder, with the key kept outside the repository. | Requested on this branch: the data is to be treated as real personal data, while analyses need the geography and the name links between files. | [Wiki Guide](../Wiki-Guide.md#redacting-personal-data-pii) |
| P10 | 2026-12-10 | Domain 1 skills write to numbered folders, `outputs/01_aims/` and `outputs/02_quality/`, with the cleaning skill to follow as `outputs/03_...`. | Other domains need stable paths to read Domain 1 output, and the numbers show the order of the pipeline. | [Data Management](../Data-Management.md#output-files) |
| P9 | 2026-12-10 | Domain 1 skills check their structured output with Z3 before writing the readable version; on a failed check no readable file is written. | The readable file then cannot disagree with what was checked, and a reader knows the stated rules held. | [Formal Checks](../Data-Management/Formal-Checks.md) |
| P8 | 2026-12-10 | The skill must work without the MCP server, using scripts bundled in the skill folder. The MCP server is an accelerator, not a dependency. | The pull request may contain only skill folders, test runs start from a clean checkout, and reviewers may not have network access to our Worker. | [Architecture](../Architecture.md) |
| P7 | 2026-12-10 | The MCP server serves aggregates only. No names, no record identifiers, no row-level data. | The brief says to treat names as real personal data, and a Worker is a public endpoint. | [MCP Server](../Architecture/MCP-Server.md) |
| P6 | 2026-12-10 | Use `createMcpHandler` from the Cloudflare Agents SDK (stateless, Streamable HTTP at `/mcp`). | It is what Cloudflare's current guide and templates use. The older `McpAgent` API is marked deprecated. | [MCP Server](../Architecture/MCP-Server.md) |
| P5 | 2026-12-10 | Report recent trends by **reporting date** and by **alert date**, and mark the last 7 days of any onset-date curve as incomplete. | Onset-date counts for recent days are incomplete and look like a decline. | [Analytical Pitfalls](../Data/Analytical-Pitfalls.md) |
| P4 | 2026-12-10 | De-duplicate the line list with the staged rule on [Data Quality](../Data/Data-Quality.md) before computing anything. | It gives 51,672 records against the brief's 51,673. Exact-row de-duplication leaves about 800 duplicates in. | All indicators |
| P3 | 2026-12-10 | Weeks are ISO weeks, Monday to Sunday. The extract covers ISO week 10 (from 2 March) to the first two days of week 18. | Standard for epidemiological reporting; the data starts on a Monday. | [Indicator Catalogue](../SitRep/Indicator-Catalogue.md) |
| P2 | 2026-12-10 | Skill name: `sitrep`. | Short, and it is the word a user would type. | [Skill Design](../Skill/Skill-Design.md) |
| P1 | 2026-12-10 | Wiki follows Azure DevOps wiki conventions: hyphenated file names, `.order` files, parent page plus same-named folder. | "DevOps style" was the request; these conventions also render acceptably elsewhere. | [Wiki Guide](../Wiki-Guide.md) |

## How to add an entry

Add a row with the next number, the date, the decision in one sentence, the reason in one sentence, and who decided. If a decision replaces an earlier one, say so in the new row and strike through the old one rather than deleting it.
