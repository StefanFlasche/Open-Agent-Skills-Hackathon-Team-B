# PII redaction report: outbreak_data_2026-04-29

Run 2026-12-10 15:47 UTC: outbreak_data_2026-04-29. Mode: redact. Status: **redacted**. 3 of 8 data files hold personal data; 7 columns redacted (113,613 cells), 113,613 vault entries, key id `e7be9481235e3a65`.

No cell value or token is quoted in this report. Column decisions and their evidence are in `_pii_columns.csv`.

## Redacted columns

| File | Column | Holds | Action | Replaced with | Cells | Distinct values | Detected by | State |
|---|---|---|---|---|---|---|---|---|
| `contacts.csv` | `from` | Person name | pseudonymise | `PER-` + 12 hex characters | 6,354 | 4,470 | `dictionary:name` (high) | redacted now |
| `contacts.csv` | `to` | Person name | pseudonymise | `PER-` + 12 hex characters | 6,354 | 6,354 | `dictionary:name` (high) | redacted now |
| `linelist.csv` | `id` | Record identifier | pseudonymise | `REC-` + 12 hex characters | 49,223 | 48,728 | `header:id` (medium) | redacted now |
| `linelist.csv` | `case_name` | Person name | pseudonymise | `PER-` + 12 hex characters | 50,056 | 49,479 | `header:name` (high) | redacted now |
| `serosurvey.csv` | `participant_id` | Record identifier | pseudonymise | `REC-` + 12 hex characters | 542 | 542 | `header:id` (medium) | redacted now |
| `serosurvey.csv` | `contact_name` | Person name | pseudonymise | `PER-` + 12 hex characters | 542 | 542 | `header:name` (high) | redacted now |
| `serosurvey.csv` | `named_by` | Person name | pseudonymise | `PER-` + 12 hex characters | 542 | 433 | `dictionary:name` (high) | redacted now |

## Kept: geography and facility

Not personal data in this project: places and facilities, including facility coordinates.

- `alerts`: `health_zone`, `ward`
- `contacts`: `health_zone`, `ward`
- `facilities`: `hospital`, `ward`, `longitude`, `latitude`
- `linelist`: `health_zone`, `ward`, `hospital`
- `mobility`: `origin`, `destination`
- `population`: `ward`
- `serosurvey`: `health_zone`, `ward`
- `vaccinations`: `health_zone`, `ward`

## Kept: quasi-identifiers

Not identifying on their own, but together (age, sex, ward, dates) they can single a person out, especially for rare combinations. Do not share row-level files outside the team without a person checking this risk.

- `contacts`: `contact_age`, `contact_sex`, `date_first_contact`, `date_last_contact`, `date_vaccination`
- `linelist`: `sex`, `age`, `date_onset`, `date_reporting`, `date_test`, `date_admission`, `date_outcome`, `date_first_contact`, `date_last_contact`, `date_vaccination`
- `serosurvey`: `date_sampled`, `age`, `sex`

## Needs attention

- **Open:** record identifiers were pseudonymised: `linelist.csv` column `id`, `serosurvey.csv` column `participant_id`. They are not names, but they link a row to the source system. If the team decides they may stay as they are, set `action` to `keep` and `decided_by` to the person's name in `_pii_columns.csv`, then run redact on a fresh extraction.

## Files

| File | Rows | State | SHA-256 now |
|---|---|---|---|
| `alerts.csv` | 1,740 | no personal data | `66595b56228da0f1c0bdc3d4e6a162ad8fdfe21f9496a6a36e061639c965d949` |
| `contacts.csv` | 6,354 | redacted now | `d0a0ae6f71e8d8c869bf8e84ecc712f77decc8792cd0fab3c50c8eaf8948ce33` |
| `facilities.csv` | 30 | no personal data | `52cec5826410656500305097ec1c1979f2b5148d0e4683817ef177fc2545234b` |
| `linelist.csv` | 52,957 | redacted now | `f46ed8dd18dfd6b727d849ec29b03eac4ec7f36824c9d116ad75a53561475afc` |
| `mobility.csv` | 900 | no personal data | `48a2a510799c40e4d8c900c8a256faf7d81dbce1d7477734f449e331f87f1e5b` |
| `population.csv` | 120 | no personal data | `f59257a620585d8de9bec423e2dc40698dc8290952e3b9b5c2650951f9eb41c8` |
| `serosurvey.csv` | 542 | redacted now | `2de37d5918068c91f204844fd0e777f25181f85255ae1fb808076c18ce84208c` |
| `vaccinations.csv` | 1,080 | no personal data | `32af7787c38176954bf2a20928d747b70306ceccaeaab6ccfbdec16e011176be` |
| `data_dictionary.csv` | | data dictionary, used as evidence, not redacted | |

## Vault and key

- Vault: `data-scenario-B/raw/extracted_files/outbreak_data_2026-04-29/_pii_vault.enc.json`. The original value of every redacted cell, with its row key (`pii_key`) and token, encrypted with AES-256-CBC and authenticated with HMAC-SHA256.
- Key: `~/.pii-vault/Open-Agent-Skills-Hackathon-Team-B.key` (key id `e7be9481235e3a65`). Without it the vault cannot be opened. Back it up, never commit it, and never send it with the data.

Check the vault, or restore the original files into a folder outside the project:

```bash
Rscript scripts/redact_pii.R verify data-scenario-B/raw/extracted_files/outbreak_data_2026-04-29
Rscript scripts/redact_pii.R decrypt data-scenario-B/raw/extracted_files/outbreak_data_2026-04-29 --out ~/pii-restored
```

Script: `scripts/redact_pii.R` (R), spec version 1.0.
