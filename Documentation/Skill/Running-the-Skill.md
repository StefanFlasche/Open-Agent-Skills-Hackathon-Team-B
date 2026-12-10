# Running the Skill

How to get a situation report out of the `teamb4-sitrep` skill on your own computer, using Claude Code. For test runs that are scored and kept, use the harness instead: see [Testing and Evaluation](Testing-and-Evaluation.md).

[[_TOC_]]

## What you need

| Need | Why |
|---|---|
| The repository, on branch `TeamB4` | It holds the skill (`.agents/skills/teamb4-sitrep/`) and the data (`data-scenario-B/`) |
| Python 3 with `pandas` and `openpyxl` | The skill's scripts read the Excel workbook with them. Nothing else is installed |
| Claude Code (the VS Code extension or the terminal) | It reads the skill from the project and runs the scripts |

No network is needed once the two Python libraries are installed.

## 1. Install pandas and openpyxl

Run these in a terminal, in the repository folder.

```text
python3 -m pip install -r .agents/skills/teamb4-sitrep/requirements.txt
```

Then check:

```text
python3 -c "import pandas, openpyxl; print('ok')"
```

If it prints `ok`, you are done with this step.

**If pip refuses** (some systems protect the built-in Python and say "externally-managed-environment"), use a virtual environment in the repository folder:

```text
python3 -m venv .venv
.venv/bin/python -m pip install -r .agents/skills/teamb4-sitrep/requirements.txt
```

The skill tells the assistant to use `.venv/bin/python` when that folder exists. Do not commit `.venv/`.

> [!NOTE]
> The check must pass for the Python that the assistant will run, which is the `python3` its terminal finds. If the check passes in your terminal but the assistant says the libraries are missing, it is using a different Python. Let it create `.venv/` as the skill instructs.

On Windows the command is usually `py` or `python` in place of `python3`. The skill has not been tried on Windows.

## 2. Make the skill visible to Claude Code

Claude Code reads skills from `.claude/skills/`. The skill is in `.agents/skills/`, so one link is needed. Do exactly one of these, once:

- **You open the repository folder as your workspace** (what the hackathon README assumes): run `sh setup.sh` in it (Windows: double-click `setup.cmd`).
- **You open a parent folder that contains the repository** (decision D7): the parent folder needs its own `.claude/skills` link to `Open-Agent-Skills-Hackathon-Team-B/.agents/skills`.

To confirm, start a new chat and type `/`. The list should include `teamb4-sitrep`.

## 3. Start the assistant in the right folder

The skill writes to `outputs/sitrep/` **inside the folder the assistant is working in**, and the data path in your prompt is read from that folder too. So decide which folder you are in before you ask.

| You opened | Data path to use in the prompt | Report is written to |
|---|---|---|
| The repository folder | `data-scenario-B` | `outputs/sitrep/` in the repository |
| A parent folder | `Open-Agent-Skills-Hackathon-Team-B/data-scenario-B` | `outputs/sitrep/` in the parent folder, outside the repository |

- **VS Code:** File > Open Folder, choose the folder, then open the Claude panel and start a new chat.
- **Terminal:** `cd` to the folder, then run `claude`.

Start a **new chat** for each report. An old chat carries earlier instructions and files with it.

## 4. Ask for the report

Type the request in plain words and say where the data is. This is the wording we use for tests:

```text
Write a situation report on the H5N12 outbreak in Kirmi City for the Ministry of Health, using the processed data in data-scenario-B.
```

That request gives one page with two tabs: **Situation report** and **Dashboard**. To get more tabs, name the products or ask for all of them:

```text
Write the full report pack on the H5N12 outbreak in Kirmi City for the Ministry of Health, using the processed data in data-scenario-B.
```

| Ask for | Extra tab | What the assistant will need from you |
|---|---|---|
| A Disease Outbreak News | Disease Outbreak News | When and how WHO was notified; the regional and global risk levels |
| A rapid risk assessment | Rapid risk assessment | The risk levels the assessors agreed, if any |
| An external situation report | External situation report | A report number and issue date, if you want them shown |
| An EIS posting | EIS posting | Country, region, hazard, verification status, contact point and the other core details |

If you do not give what a tab needs, the tab is still made, but it is marked as an incomplete preview with a list of what is missing. Nothing is invented to fill the gap. The extra tabs with charts need `matplotlib` as well (it is in the skill's `requirements.txt`).

Things you can add to the request, all optional:

| Add | Example | Effect |
|---|---|---|
| The workbook itself | `Use data-scenario-B/processed/outbreak_data_processed_2026-04-29.xlsx` | Removes any doubt about which file is read |
| Who issues it, a report number, an issue date | `Issued by the Kirmi City incident team, report number 8, dated 29 April 2026` | Shown in the report header. The skill never invents these |
| A different period | `Use a 14-day reporting period` | Changes "this period" and "previous period" |
| Where to save | `Save the outputs in runs/teamb4-sitrep/manual` | Keeps the files out of git, because `runs/` is ignored |

> [!WARNING]
> `outputs/` is **not** git-ignored. If you let the skill write to `outputs/sitrep/` in the repository, do not commit that folder. The report holds totals only, with no names, but it is a draft that no person has checked.

To make sure the skill is used, you can also type `/teamb4-sitrep` followed by the request.

> [!NOTE]
> Whether the plain request above loads the skill on its own has not been tested. In our test runs the agent was pointed at the skill file directly. If the assistant starts writing its own analysis code, stop it and ask again with `/teamb4-sitrep`.

## 5. What you get

The assistant runs the scripts and writes the narrative between them. **You get one report file.** Every product is a tab across the top of that page; there is no separate file per product.

| File in `outputs/sitrep/` | What it is |
|---|---|
| `sitrep_2026-04-28.html` | The report, with every product as a tab. Double-click to open it in a browser. It works offline. "Print this tab" prints the tab you are looking at, or saves it as PDF |
| `sitrep_2026-04-28_summary.md` | Highlights and headline figures as text, for an email or a chat message |
| `indicators.json` | Every figure in the report, with its definition and caveats |
| `data-brief.md` | The figures as the assistant read them |
| `narrative.md` | The text the assistant wrote, with placeholders where the figures go |
| `work/` | Working files behind the other tabs. Not for sharing: it holds one row per record, without names but with record numbers. The skill puts a `.gitignore` in it so it cannot be committed by accident |

To open a tab directly, add its name to the address, for example `sitrep_2026-04-28.html#dashboard` (the others are `#external`, `#don`, `#rra` and `#eis`).

The file is named after the last day of data, not the day you ran it.

The assistant's reply should list the files, the highlights, how many duplicate rows were removed, and what a person must check. **The report is a draft until someone has checked it.** The list of checks is at the end of the skill's `SKILL.md`.

## If something goes wrong

| What you see | What to do |
|---|---|
| "No module named openpyxl" or "pandas" | Step 1 was not done for the Python the assistant uses. Let it create `.venv/`, or install the libraries and start a new chat |
| The skill is not in the `/` list | Step 2. Check that `.claude/skills` exists in the folder you opened and points at `.agents/skills` |
| The assistant cannot find the workbook | The data path in the request does not match the folder you opened. See the table in step 3 |
| The compute script stops with a message about sheets or columns | The workbook is not the processed one, or its layout has changed. The skill stops on purpose. Use the workbook in `data-scenario-B/processed/` |
| A check line says FAIL | The assistant should fix its narrative and rebuild without being asked. If it replies while a check still fails, tell it which line failed and ask it to fix that |
| The report has no map | The ward boundary file was not found or not passed. Name it in the request: `data-scenario-B/processed/areas.geojson` |

## Claude desktop app

Not tried yet. The skill is built to be uploaded there as a ZIP of its folder, with the workbook attached to the conversation. What that needs is in the [Specification](../SitRep/Specification.md#where-the-skill-has-to-run) (requirement PORT-1).
