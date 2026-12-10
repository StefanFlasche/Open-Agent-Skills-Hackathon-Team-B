# Other report products: the work-folder pipeline

Use this file when the user asks for something other than the default HTML situation report: raw data, an interactive dashboard with area filters, a static (Markdown/print) sitrep, a Disease Outbreak News (DON), a rapid risk assessment (RRA) or an EIS event posting.

All paths are inside this skill's folder; put the folder's path in front of them. `W` is a work folder in the project, by default `outputs/sitrep/work/`. Python needs `pandas`, `openpyxl` and `matplotlib` (`requirements.txt`).

The same rules as in SKILL.md apply: scripts compute, you write; never type a figure that a script did not print; never name an individual.

## 1. Shared pipeline (every product below)

1. **Inspect and map the data** (works on raw or processed workbooks, CSV folders, any column names):
   `python scripts/inspect_data.py <data files or folder> --out W/mapping.json`
   Read the profile. Open `W/mapping.json`, check every column, and fill `place`, `country`, `disease`, `issuer`, the area `labels` (e.g. Province / District) and `options.case_classes` (`["confirmed"]`, or `["confirmed","probable"]` for Ebola-style reporting). Add `reference_totals` if the user gave published totals. Ask the user if two columns could mean the same thing. Format: `references/mapping-format.md`; codes and synonyms: `references/schema.json`.
2. **Prepare:** `python scripts/prepare_data.py --mapping W/mapping.json --out W`
   It recodes, parses dates, matches areas, removes duplicates in stages, drops names, and writes `W/clean/*.csv` and `W/dq/dq_report.{json,md}`. Read the report. **Stop and tell the user** if records are more than 5% from a reference total, more than 5% of a coded column is unrecognised, an area cannot be matched, or the date range is unexpected. Add unrecognised spellings to `references/schema.json` and rerun; never edit the clean CSVs.
3. **Indicators:** `python scripts/epi_indicators.py --workdir W [--cutoff YYYY-MM-DD] [--period-days 7]`
   Agree the cut-off with the user. Read every `FLAG`: they tell the writer which days are incomplete, which areas are small and how to present fatality. Definitions: `references/epi-indicators.md`; traps: `references/pitfalls.md`.
4. **Figures** (matplotlib PNGs with caption and alt text in `W/figures/figures.json`):
   `python scripts/make_figures.py --workdir W [--only epicurve,map] [--annotate "YYYY-MM-DD=label"]`
   Look at each PNG before using it. Keep the captions: they carry the caveats.
5. **Response actions:** `python scripts/build_actions.py --workdir W [--log actions.csv]`
   Ask whether the user has a log of actions (IMS log, meeting notes, partner reports); one action per row with its source. Pillars: `references/pillars.json`. Pillars with no information are shown as "No information received", never as "not done".
6. **Risk assessment** (when the product needs it):
   `python scripts/suggest_risks.py --workdir W` drafts likelihood and consequences with rules and evidence. Show them to the user; agree changes and which categories (national, regional, global) to assess. Copy to `W/risk/risks.json` and change only `likelihood`, `consequences`, `evidence`, `categories`, `overall` and `confidence`; never type a `risk` level. Categories with no risk questions (typically Regional and Global) take their level from the assessors as `"overall": {"Regional": {"level": "Moderate", "reason": "<one or two sentences from the assessors>"}}`. The `reason` is printed in the report as written: put only the assessors' words there, or leave it out and the draft marks it MISSING. Remove categories nobody will assess. Then `python scripts/render_risks.py --workdir W`. Method and wording: `references/risk-method.md`; scales: `references/scales.json`.

## 2. Products

### Interactive dashboard (area filters, scenarios, risk matrix, gaps, data quality)
1. Shared steps 1–3, plus 5 and 6 if wanted.
2. `python scripts/build_interactive.py --workdir W --out W/report/sitrep_<cutoff>.html [--title "…"] [--gaps gaps.json]`
   Every section is computed in the browser from aggregated tables; sections with no data are hidden and listed in the console; tell the user why each is hidden. Default gaps: `references/default_gaps.json`.
3. Open it in a browser: no console errors; the area filter changes the summary.
4. Save the summary text to a file and run `scripts/check_numbers.py` on it.
5. Human review: risk scores, scenario wording (scenarios are qualitative, not projections), actions taken from the log.

### Static situation report (Markdown, prints to PDF)
1. Shared steps 1–5 (6 optional).
2. `python scripts/fill_template.py --workdir W --template assets/sitrep-static-template.md --out W/report/sitrep.md --set number=N --set issued="DATE"`
3. Write every `<!-- WRITE: -->` block following `references/products/sitrep-style.md`. Delete sentences with `[MISSING: …]` that the data cannot fill.
4. Check, then `python scripts/md_to_html.py --md W/report/sitrep.md --out W/report/sitrep.html`

### Disease Outbreak News (DON)
1. Shared steps 1–6; figures `--only epicurve,map` are enough. Ask the user for the regional and global risk levels (a DON states them).
2. `python scripts/fill_template.py --workdir W --template assets/don-template.md --out W/report/don.md --thousands space --set country_title="Country" --set published="30 April 2026" [--set don_id=… --set url=…]`
3. `python scripts/draft_don.py --workdir W --don W/report/don.md --country "Country" [--notified "On … notified WHO of …"] [--previous-don YYYY-MM-DD]`
   Drafts all seven sections from the data and `references/disease_library.json`; prints each `[MISSING: …]`.
4. Supply each MISSING item from the user (never guess), read every `<!-- REVIEW: -->` note, keep "Situation at a glance" to one paragraph of 150–220 words, drop internal or test response entries. Style: `references/products/don-style.md`.
5. Check, then `python scripts/md_to_html.py --md W/report/don.md --out W/report/don.html --css assets/don.css`. If the user cannot supply a MISSING item yet, add `--allow-unfinished` and say clearly that the HTML is a preview, not a releasable draft.
6. A DON is a public WHO product; the library text and the travel and trade position need expert clearance.

### Rapid risk assessment (RRA)
1. Shared steps 1–6.
2. `python scripts/fill_template.py --workdir W --template assets/rra-template.md --out W/report/rra.md --set date="DATE" --set version="1" [--set previous="…"]`
3. Write the WRITE blocks using `references/products/rra-style.md` and `references/risk-method.md`. Leave action checkboxes unticked unless the user says which were agreed.
4. Check, then `md_to_html.py` to `W/report/rra.html`.
5. Tell the user the level and confidence per category and what the team still has to decide.

### EIS event posting (restricted, for IHR National Focal Points)
1. Shared steps 1–3 and 5 (6 if the user wants the risk paragraph drafted).
2. Ask the user for the core details (country, region, hazard, syndrome, aetiology, verification, IHR assessment, contact point). Never take contact details from other documents.
3. `python scripts/fill_template.py --workdir W --template assets/eis-template.md --out W/report/eis.md --set country="…" --set region="…" --set event_id="to be assigned" --set created="…" --set updated="…" --set eis_status="…" --set verification="…" --set hazard="…" --set syndrome="…" --set aetiology="…" --set lab_confirmed="…" --set ihr_assessment="…" --set contact_point="…"`
4. Write the WRITE blocks following `references/products/eis-style.md`; under about 800 words.
5. Check, then `python scripts/md_to_html.py --md W/report/eis.md --out W/report/eis.html --banner "Restricted: National IHR Focal Points. Draft for review."`

## 3. Template filling and checks (all Markdown products)

- When finished, copy the report files (`W/report/*.html`, `*.md`) to the folder the user asked for, or tell them the work-folder path.

- Placeholders (`{{counts.cases}}`, `{{fig:epicurve}}`, `{{table:areas1}}`, `{{?x}}…{{/x}}`, …): `references/placeholders.md`. `fill_template.py` prints the figures used, the WRITE blocks to fill and the MISSING values.
- **Check numbers:** `python scripts/check_numbers.py --report W/report/<file>.md --indicators W/indicators/indicators.json`. Fix every FAIL; each WARN number must come from the work folder, a stated outside source, or be a fixed parameter.
- `md_to_html.py` writes one self-contained HTML file (figures embedded) and refuses while WRITE or MISSING markers remain; `--allow-unfinished` gives a preview only.
