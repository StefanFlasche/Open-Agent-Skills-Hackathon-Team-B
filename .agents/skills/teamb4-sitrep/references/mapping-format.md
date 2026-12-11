# Mapping file format

`inspect_data.py` writes a first version; check and complete it by hand. Paths are relative to the mapping file. The values in the example below only show the format: never copy an issuer, a country or reference totals from it. Set them only if the user gave them.

```json
{
  "place": "Kirmi City",
  "country": "Ostloora",
  "disease": "Pandemic influenza A(H5N12)",
  "issuer": "Ministry of Health, Ostloora",
  "labels": {"area1": "Health zone", "area2": "Ward"},
  "tables": {
    "linelist":     {"file": "data/outbreak.xlsx", "sheet": "linelist",
                     "columns": {"id": "id", "classification": "case_type", "area2": "ward", "date_report": "date_reporting", "...": "..."}},
    "population":   {"file": "data/outbreak.xlsx", "sheet": "population", "columns": {"area2": "ward", "age_group": "age_group", "population": "population"}},
    "alerts":       {"...": "..."},
    "vaccinations": {"...": "..."},
    "contacts":     {"...": "..."},
    "facilities":   {"...": "..."},
    "serosurvey":   {"...": "..."}
  },
  "boundaries": {"file": "data/areas.geojson", "area2_field": "ward", "area1_field": "health_zone", "population_field": "population"},
  "options": {
    "dayfirst": false,
    "fix_swapped_onset_report": true,
    "blank_impossible_report_dates": true,
    "dedup_min_agree": 6,
    "case_classes": ["confirmed"],
    "reference_totals": {"records": 51673, "confirmed": 8642, "deaths": 122}
  }
}
```

## Canonical columns

`columns` maps canonical name → source column. Leave out what the data does not have.

| Table | Canonical columns (required in bold) |
|---|---|
| linelist | id, name, **classification**, sex, age, area1, **area2**, date_onset, **date_report**, date_test, date_admission, hospital, outcome, date_outcome, date_first_contact, date_last_contact, vaccination_status, date_vaccination, healthcare_worker |
| population | area1, **area2**, age_group, **population** |
| alerts | **date**, area1, **area2**, **alerts**, investigated, validated |
| vaccinations | **date**, area1, **area2**, **doses** |
| contacts | area1, **area2**, contact_name, named_by, age, sex, date_first_contact, date_last_contact, became_case, **status** |
| facilities | **hospital**, area2, type, **beds**, longitude, latitude |
| serosurvey | area2, contact_name, date_sampled, age, sex, **result** |

`area2` is the finest geographic unit used for maps and tables (ward, health zone, district). `area1` is the grouping above it (health zone, province). If the data has only one level, map it to `area2` and leave `area1` out.

## Options

| Option | Default | Meaning |
|---|---|---|
| dayfirst | false | Read ambiguous text dates as day/month |
| fix_swapped_onset_report | true | Swap onset and reporting dates when onset is later |
| blank_impossible_report_dates | true | Blank the reporting date when it is after the test date |
| dedup_min_agree | 6 | Columns two rows must share (excluding id and name) to be merged |
| case_classes | ["confirmed"] | Classifications counted as cases by the indicator skill |
| reference_totals | {} | Published totals to reconcile against: records, confirmed, deaths |
