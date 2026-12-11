### 2026-12-10 15:47 UTC: outbreak_data_2026-04-29

- **Status:** Redacted. 3 of 8 data files held personal data: 7 columns redacted, 113,613 cells, 113,613 entries in the vault. Data extract date: 29 April 2026.
- **Kept as not personal data (geography and facilities):** `alerts`: `health_zone`, `ward`; `contacts`: `health_zone`, `ward`; `facilities`: `hospital`, `ward`, `longitude`, `latitude`; `linelist`: `health_zone`, `ward`, `hospital`; `mobility`: `origin`, `destination`; `population`: `ward`; `serosurvey`: `health_zone`, `ward`; `vaccinations`: `health_zone`, `ward`.
- **Kept, quasi-identifiers (Open: re-identification risk to be checked before row-level data leaves the team):** `contacts`: `contact_age`, `contact_sex`, `date_first_contact`, `date_last_contact`, `date_vaccination`; `linelist`: `sex`, `age`, `date_onset`, `date_reporting`, `date_test`, `date_admission`, `date_outcome`, `date_first_contact`, `date_last_contact`, `date_vaccination`; `serosurvey`: `date_sampled`, `age`, `sex`.
- **Needs attention:**
  - **Open:** record identifiers were pseudonymised: `linelist.csv` column `id`, `serosurvey.csv` column `participant_id`. They are not names, but they link a row to the source system. If the team decides they may stay as they are, set `action` to `keep` and `decided_by` to the person's name in `_pii_columns.csv`, then run redact on a fresh extraction.
- **Vault:** `data-scenario-B/raw/extracted_files/outbreak_data_2026-04-29/_pii_vault.enc.json` (key id `e7be9481235e3a65`). Report: `data-scenario-B/raw/extracted_files/outbreak_data_2026-04-29/_pii_report.md`. Script: `scripts/redact_pii.R` (R).

**Redacted fields:**

| File | Column | What it holds | Replaced with | Cells |
|---|---|---|---|---|
| `contacts.csv` | `from` | Person name | `PER-` + 12 hex characters | 6,354 |
| `contacts.csv` | `to` | Person name | `PER-` + 12 hex characters | 6,354 |
| `linelist.csv` | `id` | Record identifier | `REC-` + 12 hex characters | 49,223 |
| `linelist.csv` | `case_name` | Person name | `PER-` + 12 hex characters | 50,056 |
| `serosurvey.csv` | `participant_id` | Record identifier | `REC-` + 12 hex characters | 542 |
| `serosurvey.csv` | `contact_name` | Person name | `PER-` + 12 hex characters | 542 |
| `serosurvey.csv` | `named_by` | Person name | `PER-` + 12 hex characters | 542 |

Each redacted file also has a new first column `pii_key`, the row key that links each row to its original values in the vault.
