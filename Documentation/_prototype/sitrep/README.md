# SitRep HTML prototype

A throwaway prototype of the report described in `Documentation/SitRep/Specification.md`. It exists to test the design, not to be the skill. It is deliberately **outside** `.agents/skills/`, so the no-skill baseline can still be run.

Open `out/sitrep_2026-04-28.html` in a browser to see the result.

## What is here

| File | What it does |
|---|---|
| `compute_indicators.py` | Reads the processed workbook, removes duplicate records, writes `indicators.json`. Needs pandas and openpyxl. |
| `narrative.md` | The text blocks, with placeholders where figures go. **Sample text written by hand for the prototype.** In the skill, the model writes this. |
| `template.html` | Page skeleton, styles and the small interaction script. |
| `build_report.py` | Indicators + narrative + ward boundaries → one HTML file and a text summary. Standard library only. Never opens the workbook. |
| `check_report.py` | Checks the built file: size, nothing loaded from outside, figures match the indicators file, no typed figures in the narrative, no names. |
| `out/` | Built outputs: the report, the text summary and the indicators file. Aggregates only. |

## Rebuild

From this folder, with a Python that has pandas and openpyxl:

```bash
python3 compute_indicators.py --data ../../../data-scenario-B --out out/indicators.json

python3 build_report.py --indicators out/indicators.json --narrative narrative.md \
  --geo ../../../data-scenario-B/processed/areas.geojson \
  --out out/sitrep_2026-04-28.html --summary-out out/sitrep_2026-04-28_summary.md \
  --title "Pandemic influenza A(H5N12), Kirmi City: Situation Report" \
  --report-number 1 --issue-date 2026-04-29 --issuer "Ministry of Health, Ostloora"

python3 check_report.py --html out/sitrep_2026-04-28.html --indicators out/indicators.json \
  --narrative narrative.md --data ../../../data-scenario-B
```

The first step takes about 10 seconds. The other two take under a second, apart from the names check, which reads both workbooks.

## What it found

See "Prototype findings" in `Documentation/SitRep/Specification.md`.
