# Reference Dataset Suggestion Guide

After inspecting the extracted CSV files (and sibling files in the workspace such as `data-scenario-B/raw/*.geojson`), observe structural patterns across all datasets and recommend the reference datasets needed for downstream validation, cleaning, standardisation, and analysis.

## 1. What to observe in the extracted datasets

Scan column names, inferred types, cardinality, missingness, and cross-table overlaps (without exposing PII values):

| Observation in extracted CSVs | Reference dataset category | What to suggest |
|---|---|---|
| Administrative/location columns (`ward`, `health_zone`, `district`, `region`, `origin`, `destination`, `latitude`, `longitude`) | `geographic` | Authoritative administrative unit & hierarchy lookup (e.g. `ward -> health_zone`, canonical spellings, area, spatial boundaries such as `areas.geojson` / `health_zones.geojson`) and typo-alias mapping if messy variants are observed. |
| Facility / provider / lab columns (`hospital`, `facility`, `clinic`, `lab`) | `facility` | Master health facility registry (canonical facility name, ID, type such as referral/local, parent ward/district, bed capacity, coordinates — e.g. `facilities.csv`). |
| Population / demographic denominator needs (`age`, `age_group`, `sex`, `ward`, `doses`, `alerts`) | `demographic` | Census / denominator table by administrative unit and age/sex strata (e.g. `population.csv`) to validate age-group bands and compute incidence/coverage rates. |
| Low-cardinality coded or messy categorical columns (`sex`, `case_type`, `outcome`, `vaccination_status`, `status`, `result`, `type`) | `code_list` | Canonical code-list / value-set lookup tables defining allowed standard values and raw-to-standard alias mappings (especially when raw extraction advisories or observed cardinality show variant spellings, casing, or trailing whitespace). |
| Movement / mixing / network columns (`origin`, `destination`, `share_of_contacts`) | `epidemiological` | Spatial contact / mobility matrix reference (e.g. `mobility.csv`) whose `origin` and `destination` keys must validate against the geographic reference dataset. |
| Schema / field metadata (`data_dictionary.csv`) | `metadata` | Canonical data dictionary / schema registry kept alongside mappings to document definitions, valid ranges, and change history. |
| External clinical / product / surveillance concepts (e.g. vaccine doses/dates, laboratory test results, disease classifications) | `epidemiological` / `code_list` | Suggest external reference tables if needed downstream (e.g. vaccine schedule/product register, lab assay sensitivity/specificity metadata, case definition criteria) — clearly marked `missing_recommended`. |

## 2. Distinguish existing vs missing reference datasets

Always separate suggestions into two clear groups:

1. **Already present in workspace (`present_in_workspace`):**
   - Reference sheets extracted alongside transactional data (e.g. `facilities.csv`, `population.csv`, `mobility.csv`, `data_dictionary.csv`).
   - Supporting files in the raw data directory (e.g. `areas.geojson`, `health_zones.geojson`).
   - State the exact relative path and which transactional columns should validate against it.
2. **Missing / recommended to create or source (`missing_recommended`):**
   - Canonical value-set / code-list tables needed to clean inconsistent raw categoricals (for example: `sex_codes`, `case_type_codes`, `outcome_codes`, `ward_aliases`).
   - Missing master registries (e.g. if a dataset has `district` or `hospital` with no matching lookup sheet in the extract).
   - State the suggested fields and the exact observation that triggered the recommendation.

## 3. Check cross-dataset join keys and risks

When two or more extracted CSVs share columns or conceptual entities:
- Note the join key (e.g. `linelist.ward` <-> `population.ward` <-> `areas.geojson#ward`).
- Flag **fragile join keys** explicitly (for example, linking `contacts` or `serosurvey` to `linelist` via person names rather than a stable unique ID, or mismatched ward semantics where `contacts.ward` is the naming case's ward).
- Check whether `_extraction_advisory.md` (from `data-extraction-skill`) flags leading/trailing spaces or numbers/dates stored as text in key or lookup columns — mention those as evidence for needing reference validation downstream.

## 4. Privacy guardrail

- Never include names, record IDs, or sample values from PII columns (`contains_pii: true`) in reference dataset suggestions, mapping configs, or summaries.
- Only cite column names, row counts, distinct counts, and structural observations.
