# Available Skills

> [!NOTE]
> **Status:** Live inventory auto-synced from `.agents/skills/` on **2026-12-10** by `wiki-publisher`.

[[_TOC_]]

## Two-Layer Skill Architecture

Analytical skills stay standalone and repo-agnostic (each with its own 12-criterion verification gate). The `modeling-audit` meta-skill certifies integrity (`M1–M12`), and the separate `wiki-publisher` skill publishes and formally registers all analytical outputs, assumptions registers, and skills into this living wiki.

::: mermaid
flowchart LR
  subgraph Analytical["Analytical & Audit Skills Layer"]
    N["outbreak-nowcast<br/>(12/12 criteria)"]
    F["outbreak-forecast<br/>(12/12 criteria)"]
    S["outbreak-severity<br/>(12/12 criteria)"]
    M["modeling-audit<br/>(12/12 integrity gates)"]
    X["Future Domain Skills<br/>(e.g. sitrep)"]
  end
  subgraph Publishing["Wiki Publishing & Registration Layer"]
    W["wiki-publisher<br/>(publish_to_wiki.mjs + check_wiki.mjs)"]
  end
  subgraph Wiki["Living Wiki (Documentation/)"]
    A["Analyses/ + .attachments/"]
    C["Skill/Available-Skills.md"]
    R["_tools/wiki_registry.json"]
  end
  N --> M
  F --> M
  S --> M
  M --> W
  X --> W
  W --> A
  W --> C
  W --> R
:::

## Project Analytical & Publishing Skills

| Skill | Purpose | Bundled Scripts | References & Templates |
|---|---|---|---|
| `modeling-audit` | Meta-skill that audits any epidemiological or statistical modeling pipeline (code, outputs, benchmarks, and written reports) for scientific integrity, anti-data-leakage (tempora... | `audit_modeling.mjs` | `leakage_and_honesty_checklist.md`, `audit_report_template.md` |
| `outbreak-forecast` | Generate a calibrated multi-week outbreak forecast and Rt trajectory from processed outbreak surveillance data in any tabular or container format (CSV, TSV, Parquet, Feather, JS... | `check_forecast.R`, `estimate_rt_methods.R`, `load_surveillance_data.R`, `run_forecast.R` | `implementation_blueprint.md`, `report_template.md` |
| `outbreak-nowcast` | Generate real-time delay-corrected outbreak nowcasts (correcting right-truncation, reporting delays, pending lab tests, and MCAR date blanking) and real-time Rt estimates (both ... | `check_nowcast.R`, `estimate_rt_methods.R`, `load_surveillance_data.R`, `run_nowcast.R` | `implementation_blueprint.md`, `report_template.md` |
| `outbreak-severity` | Estimate clinical severity indicators from processed outbreak surveillance data in any tabular or container format (CSV, TSV, Parquet, Feather, JSON, Excel, SQLite, DuckDB, RDS,... | `check_severity.R`, `load_surveillance_data.R`, `run_severity.R` | `implementation_blueprint.md`, `report_template.md` |
| `wiki-publisher` | Dump and publish outputs from any outbreak analytical skill (forecast, clinical severity, SitRep, spatial, or future domain skills) into an Azure DevOps-style markdown living wi... | `check_wiki.mjs`, `publish_to_wiki.mjs` | `wiki_conventions_and_traps.md`, `section_hub_template.md` |

## Published Wiki Outputs

- [Clinical Severity](../Analyses/Clinical-Severity.md)
- [Modeling Assumptions Register](../Analyses/Modeling-Assumptions-Register.md)
- [Modeling Integrity Audit](../Analyses/Modeling-Integrity-Audit.md)
- [Outbreak Forecast](../Analyses/Outbreak-Forecast.md)
- [Outbreak Nowcast](../Analyses/Outbreak-Nowcast.md)

## Provided Harness & Template Skills

| Skill | Purpose | Bundled Scripts | References & Templates |
|---|---|---|---|
| `ai-hackathon-testing` | Silently structures how workshop participants test the agent skill they are building during the AI hackathon. Runs either a no-skill baseline (before the skill exists) or the sk... | — | — |
| `skill-template` | Starter structure for authoring a new hackathon agent skill. Use when creating a new skill in .agents/skills/ and you need a consistent layout for inputs, instructions, outputs,... | — | — |

## Publishing & Registering Any New Skill Output in the Wiki

After any analytical skill finishes and passes its verification script (and `modeling-audit`), publish and formally register everything via `wiki-publisher`:

```bash
node .agents/skills/wiki-publisher/scripts/publish_to_wiki.mjs \
  --mode analysis \
  --wiki-root Documentation \
  --section Analyses \
  --page My-New-Analysis \
  --source-dir outputs/my_analysis \
  --skill my-skill-name

node .agents/skills/wiki-publisher/scripts/publish_to_wiki.mjs \
  --mode register \
  --wiki-root Documentation \
  --skills-dir .agents/skills

node .agents/skills/wiki-publisher/scripts/check_wiki.mjs \
  --wiki-root Documentation \
  --managed-sections Analyses \
  --skills-dir .agents/skills
```
