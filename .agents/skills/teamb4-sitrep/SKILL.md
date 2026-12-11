---
name: teamb4-sitrep
description: Write outbreak reports from line-list data as one self-contained HTML page with tabs. Situation report and dashboard by default, plus Disease Outbreak News, rapid risk assessment, external sitrep or EIS posting.
---

# Outbreak situation report (SitRep) and related products

Produces **one HTML file** for decision-makers that opens offline. The products are tabs across the top of that one page. Do not hand over a separate file for each product: the page is the only report.

## Choose the tabs

| The user asks for | Tabs in the page | Follow |
|---|---|---|
| A situation report, sitrep, outbreak update or epi bulletin (**default**) | Situation report, Dashboard | This file, steps 1–9 |
| A Disease Outbreak News (DON) or public outbreak notice | the default tabs, and Disease Outbreak News | also `references/workflows.md`, "Disease Outbreak News" |
| A rapid risk assessment | the default tabs, and Rapid risk assessment | also `references/workflows.md`, "Rapid risk assessment" |
| A sitrep in the fixed external format | the default tabs, and External situation report | also `references/workflows.md`, "External situation report" |
| An EIS posting or IHR event notice | the default tabs, and EIS posting | also `references/workflows.md`, "EIS event posting" |
| "All products", "the full pack" or similar | all of the above. Leave out the EIS posting unless the user gave its core details | all of the above |

If the request is ambiguous, make the default tabs. A tab appears when its product exists in the work folder, so you choose the tabs by what you prepare in step 5.

**How the work is split: the scripts compute and build; you write.** Every figure comes from `compute_indicators.py`. You write the narrative with placeholders, and `build_report.py` puts the figures in. This keeps the numbers the same on every run and stops a typed figure from being wrong.

`scripts/` and `assets/` below are inside this skill's folder, the folder that holds this file. Put that folder's path in front of them in every command. Run the commands from the user's project folder.

## Inputs

- **Required:** the processed outbreak workbook (`.xlsx`) with the sheets `linelist`, `contacts`, `vaccinations`, `serosurvey`, `alerts`, `facilities` and `population`. If there is a raw and a processed workbook, use the processed one. The scripts do not clean raw data.
- **Optional:** ward boundaries as GeoJSON, one feature per ward, each with a `ward` property (for the map). If there are several GeoJSON files, use the ward one, not health zones or other areas (the build stops if the file is not a ward file); if there is a raw and a processed copy, use the processed one. Without it the report has no map.
- **Optional, from the user's request:** title, place name, issuing organisation, report number, issue date, length of the reporting period in days (default 7). Do not invent an issuer, a report number or an issue date. Leave out what was not given. "For the Ministry" names the reader, not the issuer: set an issuer only when the user says who issues the report.

If you cannot find the workbook, ask for it. Do not ask about anything else before starting.

## Tools and resources

- Python 3 with `pandas`, `openpyxl` and `matplotlib` (listed in `requirements.txt`; the default tabs need only the first two). Check first: `python3 -c "import pandas, openpyxl"`. If they are missing, install them, in a virtual environment at `.venv/` if the system Python refuses. If you use `.venv/`, write `.venv/bin/python` in place of `python3` in every command below. If they cannot be installed, stop and tell the user. Nothing else needs the network.
- `scripts/compute_indicators.py`: removes duplicate records and computes every indicator.
- `scripts/data_brief.py`: lists every figure you may cite, with its placeholder.
- `scripts/build_report.py`: builds the page, with every tab, and a text summary. Standard library only.
- `scripts/check_report.py`: checks the finished page.
- `assets/narrative-template.md`: the blocks you fill in, with guidance for each.
- `assets/report-template.html`, `assets/tabs.css`, `assets/tabs.js`: the page and its tabs. Do not edit them.
- For the Dashboard tab (step 4): `scripts/inspect_data.py`, `prepare_data.py`, `epi_indicators.py`, `build_actions.py`, `suggest_risks.py`, `render_risks.py`, `build_interactive.py`.
- For the other tabs (`references/workflows.md`): also `make_figures.py` (matplotlib), `fill_template.py`, `draft_don.py`, `check_numbers.py`; templates in `assets/`; schema, scales, pillars, disease library and style notes per product in `references/`.

Do not edit the scripts, and do not open the workbook yourself. The line list holds names; the scripts never output them.

## Instructions

Write everything to `outputs/sitrep/` in the project folder, unless the user names another place. `W` below is the work folder `outputs/sitrep/work`.

1. **Compute the indicators.**

   ```
   python3 scripts/compute_indicators.py --workbook <workbook.xlsx> --out outputs/sitrep/indicators.json
   ```

   Add `--period-days N` only if the user asked for a different period. If the script stops with an error, stop too and tell the user what it said. Do not work around it.

2. **Write the data brief and read all of it.**

   ```
   python3 scripts/data_brief.py --indicators outputs/sitrep/indicators.json --out outputs/sitrep/data-brief.md
   ```

   The brief is your only source of figures for the Situation report tab. Do not calculate anything yourself.

3. **Write the narrative.** Copy `assets/narrative-template.md` to `outputs/sitrep/narrative.md`, read its guidance, and write every block. Write the highlights last. The rules that matter most:
   - **Never type a figure.** Write its placeholder from the brief, such as `{{C2}}`. A date or an age is a figure too. If a figure is not in the brief, say it in words or leave it out.
   - **Never call the most recent counts a fall, a slowdown or a peak.** Recent onset-date and reporting-date counts are incomplete and will rise. Judge the trend from the period against the previous period and from complete weeks.
   - **Never say whether vaccination is working, and never give a reproduction number or a projection.** This data cannot support them.
   - **Never give a fatality figure without the reason it is uncertain** in the same paragraph.
   - **Never name or describe an individual.**
   - Keep what the data shows apart from what it may mean. Word actions as suggestions for the incident team.

4. **Prepare the work folder and the Dashboard tab.** Scripts only; you write nothing here.

   ```
   python3 scripts/inspect_data.py <workbook.xlsx> <areas.geojson> --out W/mapping.json
   ```

   The script prints a profile of every column (names and record ids are hidden) and writes a suggested mapping. Open `W/mapping.json` and set `place` and `disease`, in the user's own words. Set `issuer` and `country` only if the user named them; they may stay empty. Check each column in the mapping against the profile. Then:

   ```
   python3 scripts/prepare_data.py --mapping W/mapping.json --out W
   python3 scripts/epi_indicators.py --workdir W --align-with outputs/sitrep/indicators.json
   python3 scripts/build_actions.py --workdir W
   python3 scripts/suggest_risks.py --workdir W
   ```

   Copy `W/risk/risks.draft.json` to `W/risk/risks.json` without changing it, unless the user has given their own scores. Then:

   ```
   python3 scripts/render_risks.py --workdir W
   python3 scripts/build_interactive.py --workdir W --out W/report/dashboard.html --title "<disease>, <place>"
   ```

   Give this title without "Situation Report": the dashboard adds those words itself.

   Always pass `--align-with`: it makes the work folder use the same windows as step 1, so that every tab gives the same figures. If you used `--period-days` in step 1, pass it to `epi_indicators.py` too. Add `--issued YYYY-MM-DD` to the last command only if the user gave an issue date. If `prepare_data.py` or `epi_indicators.py` prints a `FLAG`, read it; `references/workflows.md` section 1 says when to stop.

5. **Prepare any other tab the user asked for,** following `references/workflows.md`. Skip this step for the default tabs.

6. **Build the page.** Name the file after the cut-off date printed in step 1, written as `YYYY-MM-DD`. It is the last day of data, not the date in the workbook's file name.

   ```
   python3 scripts/build_report.py --indicators outputs/sitrep/indicators.json \
     --narrative outputs/sitrep/narrative.md --geo <areas.geojson> --workdir W \
     --out outputs/sitrep/sitrep_<cut-off>.html --summary-out outputs/sitrep/sitrep_<cut-off>_summary.md \
     --title "<disease>, <place>: Situation Report" --place "<place>"
   ```

   Every file in `W/report/` becomes a tab, so that folder must hold only what the user asked for this time: delete a product left there by an earlier request. Add `--issuer`, `--report-number` and `--issue-date YYYY-MM-DD` only if the user gave them. Leave `--status` alone: the report is a draft until a person has checked it. If the build stops on an unknown placeholder, correct the narrative from the brief. Do not replace the placeholder with a typed figure. If it stops because two tabs give different values for a figure, rerun step 4 with `--align-with`; never edit a figure by hand. The build prints the tabs it made and which of them are incomplete.

7. **Check the page.**

   ```
   python3 scripts/check_report.py --html outputs/sitrep/sitrep_<cut-off>.html \
     --indicators outputs/sitrep/indicators.json --narrative outputs/sitrep/narrative.md --workbook <workbook.xlsx>
   ```

   Every line must say PASS. If one fails, fix the narrative, rebuild and check again. If the narrative cannot fix it, tell the user which check failed.

8. **Read your narrative once more against the brief.** The check cannot tell whether a sentence is true. For each sentence about a trend or a comparison, find the figures in the brief that support it. Correct or remove any that are not supported, then rebuild and check. One careful pass is enough; do not keep polishing.

9. **Reply to the user** with:
   - where the page and the other files are, and which tabs it has;
   - the highlights, copied from the summary file, not from memory;
   - how many duplicate rows were removed, and the cut-off date;
   - any tab the build marked as incomplete, and what is still needed for it;
   - that the report is a draft, and the list under "A person must check" below.

## Outputs

In `outputs/sitrep/`:

| File | What it is |
|---|---|
| `sitrep_<cut-off>.html` | **The report: one file with every product as a tab.** Opens offline. Each tab prints to paper or PDF |
| `sitrep_<cut-off>_summary.md` | Highlights and headline figures as text, for an email or a chat message |
| `indicators.json` | Every figure in the Situation report tab, with definitions and caveats. Aggregates only |
| `data-brief.md` | The figures as you read them |
| `narrative.md` | The narrative as you wrote it, with placeholders |
| `work/` | Working files for the other tabs. Not a deliverable. It holds record-level rows without names, so do not share or commit it |

## Success criteria

- `check_report.py` prints PASS on every line.
- There is one HTML file, and every product the user asked for is a tab in it.
- The first screen gives the cut-off date, the trend and the headline figures, and can be read in a minute.
- No sentence describes incomplete recent counts as a fall.
- Every figure in the Situation report tab is in `indicators.json`; none was typed. Figures shared by two tabs agree.
- No name or record identifier appears in the page.

## Limitations and human review

The Situation report tab needs the processed workbook and does not clean raw data. The page is built around that tab, so with raw data only, stop and tell the user. The skill does not estimate reproduction numbers, make projections, assess vaccine effectiveness, or check figures against sources outside the workbook. It reports on the whole extract and cannot rebuild an earlier date. It expects the sheet and column names of the processed workbook and stops if they differ. The Dashboard tab shows illustrative scenarios, which are not forecasts; say so if the user asks about them.

**A person must check before the report is used:**

- the headline figures, against the indicators file and any totals already published;
- the trend statement in the highlights;
- the hospital capacity estimate, against bed returns;
- every suggested action;
- that nothing identifies an individual, especially in small wards;
- in the Dashboard and the other tabs: every risk score and level (they are suggestions made by rules, not an agreed assessment), the scenario wording, each link to an outside page, actions taken from a log, every `<!-- REVIEW: -->` note, and disease-library text (background, advice, travel position). A DON, RRA or EIS posting needs clearance by the responsible WHO team before release.


## Assumptions Checklist
Record and verify all reporting assumptions alongside `check_report.py` / `check_numbers.py` before releasing the HTML SitRep:
- [ ] **Processed input & cut-off hygiene (`origin: Data-dictated`)**: Processed workbook is verified and the data cut-off date is stated prominently on every tab (`handling: Sensitivity`).
- [ ] **Reporting-delay decline fallacy guard (`origin: Data-dictated`)**: Incomplete recent onset days are flagged visually and textually so reporting delays are never described as an epidemic decline (`handling: Bias-Analysis`).
- [ ] **Dual CFR & pending-outcome caveats (`origin: Analyst choice`)**: Naive CFRs among all confirmed and resolved cases are clearly qualified as bounded descriptive ratios; delegate delay-adjusted CFR/IFR to `severity-estimation` (`handling: Limitation`).
- [ ] **No unverified modelling claims (`origin: Operational`)**: Zero inline $R_t$, forecast, or crude vaccine-effectiveness claims (delegate to `rt-estimation`, `forecasting`, and `intervention-effectiveness`) (`handling: Limitation`).
- [ ] **Bed proxy & privacy (`origin: Operational`)**: Clinical outcome-based bed proxies are qualified against live facility returns; zero PII or unsafe small-cell disclosures appear in any tab (`handling: Sensitivity`).
