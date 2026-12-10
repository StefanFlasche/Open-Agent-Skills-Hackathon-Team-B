# Glossary

Terms as they are used in the brief, the data and this wiki.

## Outbreak and surveillance

| Term | Meaning here |
|---|---|
| Alert | A person who matches the case definition (influenza-like illness) and is picked up by surveillance. Many alerts are other illnesses. |
| Investigated | An alert that the surveillance team followed up. Not all are, and the share differs by ward. |
| Validated | An investigated alert that passed validation. Each validated alert is one line list record. |
| Suspected case | A validated alert not yet tested. In the data: `date_test` is blank. |
| Confirmed case | A validated alert that tested positive. |
| Not a case | A validated alert that tested negative. Also called "ruled out". |
| Alerts not ruled out | Confirmed plus suspected. The brief counts deaths on this basis. |
| Line list | A table with one row per person (here, per validated alert). |
| Date of onset | The day symptoms started. |
| Date of reporting | The day the alert was investigated and entered in the line list. |
| Reporting delay | Days from onset to reporting. Median 4 days for confirmed cases. |
| Right truncation | Recent days look low because some people who fell ill then have not been reported yet. |
| Positivity | Confirmed as a share of all tested (confirmed plus not a case). |
| Attack rate | Cases per head of population, usually per 100,000, over a stated period. |
| CFR | Case fatality ratio: deaths as a share of cases. Sensitive to how pending outcomes are handled. |
| Contact | A person named by a notified case as someone they were in contact with. |
| Secondary attack rate | Share of contacts who became cases. |
| Serosurvey | A survey that tests blood for antibodies, to find people who were infected whether or not they were ever reported. |
| Sensitivity and specificity | For a test: the share of true positives it detects, and the share of true negatives it correctly clears. The serosurvey test: 87.3% and 98.9%. |
| Reactive vaccination | Vaccinating in areas after cases are notified there, as opposed to vaccinating everywhere in advance. |
| ISO week | Week running Monday to Sunday, numbered within the year. 2 March 2026 starts week 10. |
| SitRep | Situation Report: a regular, structured summary of an emergency for decision-makers. |

## Geography

| Term | Meaning here |
|---|---|
| Ostloora | The (fictional) country. |
| Kirmi City | The affected city: 30 wards, about 858,000 people. |
| Health zone | A group of 6 wards. There are 5: Lifelo, Mita, Ostan, Renna, Renren. |
| Ward | The smallest area in the data. Population ranges from 1,300 (Feka) to 83,900 (Ilvelko). |
| Referral hospital | Ilvelko Hospital, which also admits cases from other wards. Every other hospital is "local". |

## Hackathon and tooling

| Term | Meaning here |
|---|---|
| Agent skill | A folder with a `SKILL.md` (instructions plus a name and description) and optional scripts and reference files, which an AI assistant loads when the task matches. |
| `SKILL.md` | The skill's instruction file. Its front-matter `description` is what the assistant uses to decide whether to load it. |
| No-skill baseline | The same task done by the assistant without our skill. The reference point for judging whether the skill helps. |
| Worktree | A separate checkout of the repository on its own branch. Each test run gets one under `runs/`. |
| MCP | Model Context Protocol: a standard way for an AI assistant to call tools and read data from an external server. |
| MCP server | A service that offers tools over MCP. Ours is planned to run on a Cloudflare Worker. |
| Cloudflare Worker | Cloudflare's serverless runtime. It runs JavaScript and TypeScript with a Node.js compatibility layer; it is not a full Node.js server. |
| Streamable HTTP | The transport remote MCP servers use: a single HTTP endpoint, by convention `/mcp`. |
| CSO | The reviewer who inspects and merges skill pull requests. |
| PICOT | A way to state an aim: Population, Intervention (or exposure), Comparison, Outcome, Time. Used by the `picot-aims` skill. |
| Data-quality dimension | One kind of thing that can be wrong with data, such as representation, validity or uniqueness. The `dq-dimensions` skill uses 12; see [Data Management](../Data-Management.md#the-12-dimensions). |
| Z3 | A solver that decides whether a set of logical statements can all hold at once, and names the ones that conflict when they cannot. Used to check Domain 1 output files. |
| SMT-LIB, `.smt2` | The standard text format for statements given to solvers such as Z3. The Domain 1 checks save their statements in it. |
| Domain | One of the four areas of work in the hackathon. Ours is Domain 4, reporting and visualisation. |
