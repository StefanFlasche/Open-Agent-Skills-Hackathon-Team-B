# MCP Server

Proposed design for the MCP server on a Cloudflare Worker. Status: **Proposed**; nothing is built.

The Cloudflare details on this page were checked against Cloudflare's developer documentation on 10 December 2026 (the "Build a remote MCP server" guide and the Workers Node.js compatibility page). Check them again before building; this area changes often.

[[_TOC_]]

## What it does

Serves pre-computed, de-identified outbreak indicators to any MCP client through a small set of read-only tools. It does no analysis at request time: it looks up and returns numbers that were computed beforehand by the skill's own scripts.

## "A Cloudflare Worker running Node"

A point worth being exact about, because it affects what we can run.

- Workers do **not** run Node.js. They run JavaScript and TypeScript on Cloudflare's own runtime, with a **Node.js compatibility layer** that provides a subset of Node's built-in modules.
- The compatibility layer is switched on with the `nodejs_compat` flag. For Workers with a compatibility date of 4 August 2026 or later it is on by default.
- Most common modules work (`buffer`, `crypto`, `events`, `fs`, `http`, `path`, `stream`, `url`, `zlib`). Some are stubs that can be imported but do nothing useful, including `child_process`, `worker_threads` and `vm`.

In practice: ordinary TypeScript and most npm packages work. Anything that shells out, spawns processes or depends on native add-ons does not. We do not need any of that.

## Recommended approach

| Choice | Recommendation | Reason |
|---|---|---|
| Starting point | Cloudflare's `remote-mcp-authless` template | Current, minimal, deploys as-is |
| Server API | `createMcpHandler` from the Agents SDK | Stateless: each request gets a fresh server. It is what the current guide uses. The older `McpAgent` class is marked deprecated. |
| Transport | Streamable HTTP at `/mcp` | The standard for remote MCP servers |
| State | None | Read-only lookups. No Durable Object or database needed. |
| Data | JSON files bundled into the Worker at deploy time | The aggregates are small; nothing to provision; redeploy to update |
| Authentication | None to start; add if required | The data is aggregated and fictional. Revisit if the organisers ask ([O2](../Project/Open-Questions.md)). |
| Language | TypeScript | Template default |

If the aggregates outgrow bundling or need updating without a deploy, move them to Workers KV or R2. Neither is needed for this scenario.

### Commands

From Cloudflare's guide:

```bash
# create the project from the template
npm create cloudflare@latest -- teamb-sitrep-mcp --template=cloudflare/ai/demos/remote-mcp-authless

# run locally; the server is at http://localhost:8788/mcp
npm start

# inspect and call the tools in a browser UI
npx @modelcontextprotocol/inspector@latest

# deploy; the server is then at https://<name>.<account>.workers.dev/mcp
npx wrangler@latest deploy

# connect Claude Code to it
claude mcp add --transport http teamb-sitrep https://<name>.<account>.workers.dev/mcp
```

The `/mcp` endpoint expects MCP protocol messages. Opening it in a browser shows an error; that is normal.

## Data preparation

The Worker must not parse the workbook. The workbook is 4 MB with 53,000 line list rows and personal data in three sheets. Parsing it on each request would be slow and would put names on a public service.

Instead, a build step on a team member's machine:

::: mermaid
graph LR
  X[Processed workbook] --> P[prepare_data.py<br/>de-duplicate]
  P --> C[compute_indicators.py<br/>aggregate]
  C --> J[aggregates/*.json<br/>no names, no ids]
  G[areas.geojson<br/>health_zones.geojson] --> J
  J --> W[Worker bundle]
  W --> D[wrangler deploy]
:::

The two scripts are the ones in the skill. The server has no indicator logic of its own. See [Architecture](../Architecture.md#keeping-the-two-paths-in-step).

### Proposed aggregate files

| File | Grain | Approximate rows | Contents |
|---|---|---|---|
| `meta.json` | One object | 1 | Source file, extract date, cut-off, rows in, records after de-duplication, script version, data notes |
| `daily_cases.json` | Ward × day × case type × date basis | About 10,000 | Counts by onset, reporting and test date |
| `daily_alerts.json` | Ward × day | 1,740 | Alerts, investigated, validated |
| `daily_doses.json` | Ward × day | 1,080 | Doses |
| `daily_severity.json` | Zone × day | About 300 | Admissions and deaths among confirmed and suspected |
| `age_sex.json` | Age group × sex | About 15 | Confirmed, admitted, deaths; city level only |
| `delays.json` | Interval | About 10 | Median and quartiles |
| `contacts.json` | Zone × status | About 20 | Counts, follow-up, became cases |
| `hospitals.json` | Hospital | 30 | Beds, estimated in hospital, ever admitted |
| `serosurvey.json` | Age group; zone | About 10 | Participants, positive |
| `population.json` | Ward × age group | 120 | Census |
| `boundaries_wards.geojson`, `boundaries_zones.geojson` | | 30; 5 | As supplied |

Storing daily counts lets the server answer for any reporting period without recomputing from records.

## Proposed tools

All read-only. Names and parameters are a first draft.

| Tool | Parameters | Returns |
|---|---|---|
| `get_metadata` | none | Cut-off, extract date, record counts, de-duplication summary, data notes |
| `get_headline_figures` | `period_days` (default 7) | The headline table: cumulative, period, previous period, change |
| `get_epi_curve` | `date_basis` (onset, reporting, test, alert), `granularity` (day, week), `level` (city, zone, ward), `area` (optional) | Time series by case type, with a flag on incomplete recent days |
| `get_area_summary` | `level` (zone, ward), `period_days` | Per area: population, confirmed, rate, period counts, deaths, investigation rate, coverage |
| `get_age_sex_breakdown` | none | Cases, rates, admissions and deaths by age group and sex, including unknown |
| `get_severity` | `period_days` | Admissions and deaths by period; both fatality ratios with denominators |
| `get_surveillance_performance` | `level`, `period_days` | The funnel, investigation and validation rates, positivity, delays, completeness |
| `get_vaccination_progress` | `level` | Doses, coverage, daily supply, wards with high incidence and low coverage |
| `get_contact_tracing` | `level` | Contacts listed, per case, under active follow-up, lost, became cases |
| `get_hospital_capacity` | none | Beds and estimated patients by hospital |
| `get_serosurvey_summary` | none | Positivity (crude and adjusted), share never notified, by age group |
| `get_boundaries` | `level` (zone, ward) | GeoJSON for mapping |
| `list_indicators` | none | Indicator IDs and names from the [Indicator Catalogue](../SitRep/Indicator-Catalogue.md) |
| `get_reporting_guidance` | none | The rules from [Analytical Pitfalls](../Data/Analytical-Pitfalls.md) in brief |

### Shape of a response

Every tool returns the same envelope, so a caller always gets the definition and caveats with the number. The same fields are used for each indicator in the skill's indicators file, so the report builder can take numbers from either source: see the [Specification](../SitRep/Specification.md#data-contract).

```json
{
  "indicator": "C2",
  "name": "Confirmed cases, period",
  "value": 4376,
  "previous": 2338,
  "change_pct": 87.2,
  "period": { "from": "2026-04-22", "to": "2026-04-28", "date_basis": "reporting" },
  "definition": "Records with case_type = Confirmed case and date_reporting in the period",
  "caveats": ["494 confirmed cases have no reporting date and are not counted in any period"],
  "source": { "cutoff": "2026-04-28", "records": 51672 }
}
```

Tool descriptions matter as much as the skill's description: they are what a model reads to decide which tool to call. Each should say what the tool returns, when to use it, and when not to (for example, `get_epi_curve` with `date_basis` "onset" should say that recent days are incomplete).

## Privacy and safety

| Rule | Detail |
|---|---|
| Aggregates only | No names, no `id`, no row-level records, in the bundle or in any response |
| No free-form queries | Tools take a fixed set of parameters. There is no tool that accepts SQL or arbitrary filters. |
| Small cells | Ward-level counts are kept to totals (cases, deaths). Breakdowns by age and sex are city level only. Feka has 1,300 residents; a ward × age × sex table there could single people out. |
| Read-only | No tool writes anything |
| Nothing secret in the Worker | No credentials; the source workbook is never uploaded |
| Check before deploy | A build step that fails if any name from the workbook appears in the aggregate files |

Whether hosting even aggregated scenario data on a cloud service is acceptable is a question for the organisers ([O2](../Project/Open-Questions.md)).

## Testing the server

| Test | How |
|---|---|
| Tools list and respond | MCP Inspector against the local server |
| Numbers match the local path | Script that calls every tool and compares with a fresh `indicators.json` |
| Reference values | Compare with the [Epi Snapshot](../Data/Epi-Snapshot.md) |
| No personal data | Search every response for names from the workbook |
| Works from an assistant | Add to Claude Code with `claude mcp add`, then ask for the headline figures |

## What we still need to decide

- Where the server code lives and who can deploy it ([T5](../Project/Open-Questions.md)).
- Which Cloudflare account it is deployed to.
- Whether to add authentication.
- Whether the server should also offer a tool that returns a finished report, or only data. Proposed: data only; writing the report is the skill's job.
