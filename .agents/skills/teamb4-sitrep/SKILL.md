---
name: teamb4-sitrep
description: Write an outbreak situation report (SitRep) as one self-contained interactive HTML file from a processed line-list workbook. Use for a situation report, sitrep, outbreak update or epi bulletin.
---

# Outbreak situation report (SitRep)

Produces a situation report for decision-makers as one HTML file that opens offline, with charts, a ward map and tables inside it.

**How the work is split: the scripts compute and build; you write.** Every figure comes from `compute_indicators.py`. You write the narrative with placeholders, and `build_report.py` puts the figures in. This keeps the numbers the same on every run and stops a typed figure from being wrong.

`scripts/` and `assets/` below are inside this skill's folder, the folder that holds this file. Put that folder's path in front of them in every command. Run the commands from the user's project folder.

## Inputs

- **Required:** the processed outbreak workbook (`.xlsx`) with the sheets `linelist`, `contacts`, `vaccinations`, `serosurvey`, `alerts`, `facilities` and `population`. If there is a raw and a processed workbook, use the processed one. The scripts do not clean raw data.
- **Optional:** ward boundaries as GeoJSON, one feature per ward, each with a `ward` property (for the map). If there are several GeoJSON files, use the ward one, not health zones or other areas (the build stops if the file is not a ward file); if there is a raw and a processed copy, use the processed one. Without it the report has no map.
- **Optional, from the user's request:** title, place name, issuing organisation, report number, issue date, length of the reporting period in days (default 7). Do not invent an issuer, a report number or an issue date. Leave out what was not given. "For the Ministry" names the reader, not the issuer: set an issuer only when the user says who issues the report.

If you cannot find the workbook, ask for it. Do not ask about anything else before starting.

## Tools and resources

- Python 3 with `pandas` and `openpyxl` (listed in `requirements.txt`). Check first: `python3 -c "import pandas, openpyxl"`. If they are missing, install them, in a virtual environment at `.venv/` if the system Python refuses. If you use `.venv/`, write `.venv/bin/python` in place of `python3` in every command below. If they cannot be installed, stop and tell the user. Nothing else needs the network.
- `scripts/compute_indicators.py`: removes duplicate records and computes every indicator.
- `scripts/data_brief.py`: lists every figure you may cite, with its placeholder.
- `scripts/build_report.py`: builds the HTML report and a text summary. Standard library only.
- `scripts/check_report.py`: checks the finished report.
- `assets/narrative-template.md`: the blocks you fill in, with guidance for each.
- `assets/report-template.html`: the page. Do not edit it.

Do not edit the scripts, and do not open the workbook yourself. The line list holds names; the scripts never output them.

## Instructions

Write everything to `outputs/sitrep/` in the project folder, unless the user names another place.

1. **Compute the indicators.**

   ```
   python3 scripts/compute_indicators.py --workbook <workbook.xlsx> --out outputs/sitrep/indicators.json
   ```

   Add `--period-days N` only if the user asked for a different period. If the script stops with an error, stop too and tell the user what it said. Do not work around it.

2. **Write the data brief and read all of it.**

   ```
   python3 scripts/data_brief.py --indicators outputs/sitrep/indicators.json --out outputs/sitrep/data-brief.md
   ```

   The brief is your only source of figures. Do not calculate anything yourself.

3. **Write the narrative.** Copy `assets/narrative-template.md` to `outputs/sitrep/narrative.md`, read its guidance, and write every block. Write the highlights last. The rules that matter most:
   - **Never type a figure.** Write its placeholder from the brief, such as `{{C2}}`. A date or an age is a figure too. If a figure is not in the brief, say it in words or leave it out.
   - **Never call the most recent counts a fall, a slowdown or a peak.** Recent onset-date and reporting-date counts are incomplete and will rise. Judge the trend from the period against the previous period and from complete weeks.
   - **Never say whether vaccination is working, and never give a reproduction number or a projection.** This data cannot support them.
   - **Never give a fatality figure without the reason it is uncertain** in the same paragraph.
   - **Never name or describe an individual.**
   - Keep what the data shows apart from what it may mean. Word actions as suggestions for the incident team.

4. **Build the report.** Name the file after the cut-off date printed in step 1, written as `YYYY-MM-DD`. It is the last day of data, not the date in the workbook's file name.

   ```
   python3 scripts/build_report.py --indicators outputs/sitrep/indicators.json \
     --narrative outputs/sitrep/narrative.md --geo <areas.geojson> \
     --out outputs/sitrep/sitrep_<cut-off>.html --summary-out outputs/sitrep/sitrep_<cut-off>_summary.md \
     --title "<disease>, <place>: Situation Report" --place "<place>"
   ```

   Add `--issuer`, `--report-number` and `--issue-date YYYY-MM-DD` only if the user gave them. Leave `--status` alone: the report is a draft until a person has checked it. If the build stops on an unknown placeholder, correct the narrative from the brief. Do not replace the placeholder with a typed figure.

5. **Check the report.**

   ```
   python3 scripts/check_report.py --html outputs/sitrep/sitrep_<cut-off>.html \
     --indicators outputs/sitrep/indicators.json --narrative outputs/sitrep/narrative.md --workbook <workbook.xlsx>
   ```

   Every line must say PASS. If one fails, fix the narrative, rebuild and check again. If the narrative cannot fix it, tell the user which check failed.

6. **Read your narrative once more against the brief.** The check cannot tell whether a sentence is true. For each sentence about a trend or a comparison, find the figures in the brief that support it. Correct or remove any that are not supported, then rebuild and check. One careful pass is enough; do not keep polishing.

7. **Reply to the user** with:
   - where the report and the other files are;
   - the highlights, copied from the summary file, not from memory;
   - how many duplicate rows were removed, and the cut-off date;
   - that the report is a draft, and the list under "A person must check" below.

## Outputs

All in `outputs/sitrep/`:

| File | What it is |
|---|---|
| `sitrep_<cut-off>.html` | The report: one file, opens offline, prints to paper or PDF |
| `sitrep_<cut-off>_summary.md` | Highlights and headline figures as text, for an email or a chat message |
| `indicators.json` | Every figure in the report, with definitions and caveats. Aggregates only |
| `data-brief.md` | The figures as you read them |
| `narrative.md` | The narrative as you wrote it, with placeholders |

## Success criteria

- `check_report.py` prints PASS on every line.
- The first screen gives the cut-off date, the trend and the headline figures, and can be read in a minute.
- No sentence describes incomplete recent counts as a fall.
- Every figure in the report is in `indicators.json`; none was typed.
- No name or record identifier appears in any output.

## Limitations and human review

The skill does not clean raw data, estimate reproduction numbers, make projections, assess vaccine effectiveness, or check figures against sources outside the workbook. It reports on the whole extract and cannot rebuild an earlier date. It expects the sheet and column names of the processed workbook and stops if they differ.

**A person must check before the report is used:**

- the headline figures, against the indicators file and any totals already published;
- the trend statement in the highlights;
- the hospital capacity estimate, against bed returns;
- every suggested action;
- that nothing identifies an individual, especially in small wards.
