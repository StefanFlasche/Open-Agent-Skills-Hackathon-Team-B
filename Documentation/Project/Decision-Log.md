# Decision Log

One row per decision. Newest at the top of each table. "Proposed" entries are working assumptions that were made to get the wiki started; they become decisions when the team agrees, or get replaced.

## Decided

| # | Date | Decision | Reason | Decided by |
|---|---|---|---|---|
| D3 | 2026-12-10 | Keep a living wiki in `TeamB-Wiki/`, as a DevOps-style markdown wiki with a simple local viewer. | One place for what the team knows and has decided, readable without special tools. | Team |
| D2 | 2026-12-10 | Host the MCP server that supports the skill on a Cloudflare Worker. | Team choice. | Team |
| D1 | 2026-12-10 | Our skill is a reporting skill (Domain 4). The working idea is that it produces a SitRep. | Hackathon assignment; SitRep is the standard product for communicating an outbreak to decision-makers. | Team |

## Proposed, awaiting team agreement

| # | Date | Proposal | Reason | Affects |
|---|---|---|---|---|
| P17 | 2026-12-10 | Add standalone `outbreak-nowcast` skill combining Penalized NB-GAM (`mgcv` REML), Empirical Mack Chain-Ladder, pending-test & MCAR date-blanking correction, zero-leakage retrospective validation vs 3 naive baselines, and dual real-time Cori + EpiNow2 Rt. | Resolves the reporting-delay decline fallacy (preventing naive raw-onset `Rt < 1.0` false signals) on any right-truncated surveillance extract. | [Outbreak Nowcast](../Analyses/Outbreak-Nowcast.md) |
| P16 | 2026-12-10 | Register all skills, analysis pages, and attachments formally via `wiki-publisher --mode register`, emitting a deterministic `Documentation/_tools/wiki_registry.json` manifest verified by `check_wiki.mjs`. | Keeps `Home.md`, `Skill.md`, `Available-Skills.md`, `Analyses.md`, `.order` files, and machine-readable wiki metadata synchronized automatically. | [Available Skills](../Skill/Available-Skills.md) |
| P15 | 2026-12-10 | Cross-check effective `Rt` with BOTH Cori (2013) sliding-window and EpiNow2 generative GP-Renewal alongside mechanistic SEIR(V)/Renewal models, calling native `EpiEstim`/`EpiNow2` when installed and honestly labeling analytical/Laplace offline fallbacks otherwise. | Gives independent delay-deconvolved (`EpiNow2`) and conjugate sliding-window (`Cori`) `Rt` triangulation while staying 100% offline-capable. | [Outbreak Forecast](../Analyses/Outbreak-Forecast.md) |
| P14 | 2026-12-10 | Emit a persistent, run-specific Modeling Assumptions Register (`outputs/modeling_assumptions.csv` + `modeling_assumptions.md`) from every analytical skill run, flagging `Requires-Human-Review` items and consolidating them in `Analyses/Modeling-Assumptions-Register.md`. | Lets epidemiologists and reviewers audit every prior, structural equation, fallback, and operational caveat after a run. | [Modeling Assumptions Register](../Analyses/Modeling-Assumptions-Register.md) |
| P13 | 2026-12-10 | Every analytical skill run is audited by the standalone `modeling-audit` meta-skill (`M1–M12`) before publishing to the wiki. | Enforces data/scope honesty, zero-leakage hindcasts, anti-cheating, anti-gaming calibration, naive-baseline skill, parsimony, and zero PII across any future skill. | [Modeling Integrity Audit](../Analyses/Modeling-Integrity-Audit.md) |
| P12 | 2026-12-10 | Adapt model complexity to both available data capabilities and requested task scope (`--scope aggregate\|spatial\|clinical\|policy`), choosing the simplest justified tier (Tier 0 Renewal Rt → Tier 1A Spatial → Tier 1B Dynamic Age → Tier 2 Modular W×A SEIR(V)). | Avoids forcing heavy multi-region/age/mobility machinery onto single-region, aggregate-only, or unstratified datasets. | [Outbreak Forecast](../Analyses/Outbreak-Forecast.md) |
| P11 | 2026-12-10 | Benchmark every forecast and severity estimator against naive baselines (WIS/CRPS vs Persistence, Exponential, Linear; delay/blanking-adjusted CFR/IFR/VE vs naive ratios) using strictly zero-leakage hindcasts. | Prevents overclaiming skill from in-sample fits or uncalibrated intervals and quantifies bias corrected by adjustment. | [Analyses](../Analyses.md) |
| P10 | 2026-12-10 | All analytical skills ingest surveillance data through a format-agnostic loader supporting CSV, TSV, Parquet, Feather, JSON/NDJSON, Excel, SQLite, DuckDB, RDS, Stata/SPSS, ZIP, and mixed-format directories. | Ensures skills work on any real-world outbreak extract without hardcoding Excel sheet names or schemas. | [Available Skills](../Skill/Available-Skills.md) |
| P9 | 2026-12-10 | Keep analytical skills (`outbreak-forecast`, `outbreak-severity`, `modeling-audit`) standalone and repo-agnostic, and use a separate `wiki-publisher` skill to dump outputs, inline benchmark/audit tables, and sync the skills catalogue into `Documentation/`. | Keeps domain skills reusable outside this repo while maintaining a 12-gate verified living wiki with zero PII and zero raw LaTeX. | [Analyses](../Analyses.md) |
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
