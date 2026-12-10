# Data Dictionary

Every column in the processed workbook. The "Description" column is the text of the workbook's own `data_dictionary` sheet (identical in the raw and processed files). "Observed" is what we found in the processed file. Missing percentages for the line list are after de-duplication (51,672 records).

[[_TOC_]]

## linelist

*One row per validated alert. Alerts are people matching the case definition, whether or not they have the disease: some are other illnesses and are classified Not a case once tested negative.*

| Column | Description | Observed | Missing |
|---|---|---|---|
| `id` | Alert identifier | Integer, 2 to 6 digits. Not present in any other sheet. | 5.7% |
| `case_name` | Name of the person (fictional) | Text. Not unique: 54 names are shared by two different records. **Personal data.** | 5.5% |
| `case_type` | Classification by the date of the extract: Confirmed case (tested positive), Not a case (tested negative) or Suspected case (not tested yet) | Exactly three values. `Suspected case` if and only if `date_test` is blank. | 0% |
| `sex` | Sex | `f`, `m` | 5.7% |
| `age` | Age in years | Integer 1 to 90. There are no zeros. | 5.5% |
| `health_zone` | Health-Zone containing the ward of residence | 5 values | 0% |
| `ward` | Ward of residence | 30 values | 0% |
| `date_onset` | Date of symptom onset | 2 March to 28 April 2026 | 5.3% |
| `date_reporting` | Date the alert was investigated and entered in the line list | 2 March to 28 April. Never before onset. | 5.7% |
| `date_test` | Date the sample was tested (blank until tested) | 2 March to 28 April. Never before reporting; 0 to 4 days after. | 3.7% (all suspected) |
| `date_admission` | Date of hospital admission | 3 March to 28 April. Never before onset. | 96.0% (most were not admitted) |
| `hospital` | Hospital the case was admitted to | 30 values, "{ward} Hospital". Either the home ward's hospital or Ilvelko Hospital. | 95.8% |
| `outcome` | Outcome if known by the extract date (blank means pending) | `recovered`, `died` | 21.2% |
| `date_outcome` | Date of death or recovery | 3 March to 28 April | 21.1% |
| `date_first_contact` | First contact with the probable source case | 11 March to 26 April. Only for confirmed and suspected records. | 98.3% |
| `date_last_contact` | Last contact with the probable source case | 16 March to 28 April | 98.3% |
| `vaccination_status` | Vaccinated or unvaccinated, from the vaccination register, at any time before the extract | `vaccinated`, `unvaccinated`. "Vaccinated" means at any time, including after falling ill. | 7.9% |
| `date_vaccination` | Date of vaccination | 24 March to 28 April. Present for every `vaccinated` record and no other. | 84.2% |

> [!WARNING]
> A blank does not always mean "not applicable". About 5% of cells in most columns were blanked at random, on top of the blanks that have a meaning (not tested, not admitted, outcome pending). See [Data Quality](Data-Quality.md#blanks).

## contacts

*Contacts named by notified cases, as recorded by the contact-tracing team. Contacts are linked to cases by name.*

| Column | Description | Observed | Missing |
|---|---|---|---|
| `from` | Name of the notified case who named this contact | 4,470 distinct names. **Personal data.** | 0% |
| `health_zone` | Health-Zone containing the naming case's ward | 5 values | 0% |
| `ward` | Ward of residence of the naming case | 30 values. This is the case's ward, not the contact's. | 0% |
| `to` | Name of the contact | 6,354 distinct names: each contact appears once. **Personal data.** | 0% |
| `contact_age` | Age of the contact | Integer 1 to 90 | 0% |
| `contact_sex` | Sex of the contact | `f`, `m` | 0% |
| `date_first_contact` | First contact with the case | 6 March to 27 April | 0% |
| `date_last_contact` | Last contact with the case | 8 March to 28 April. Never before first contact. | 7.2% |
| `was_case` | Whether the contact has become a notified case | True for 582, False for 5,772 | 0% |
| `status` | case, under_followup, lost_to_followup or unknown | `case` exactly when `was_case` is True | 0% |
| `date_vaccination` | Date the contact was vaccinated | Present for 1,354 contacts (21.3%) | 78.7% |

## vaccinations

*Daily vaccine doses by ward from the vaccination register.*

| Column | Description | Observed | Missing |
|---|---|---|---|
| `date` | Date of vaccination | 24 March to 28 April, every day | 0% |
| `health_zone` | Health-Zone containing the ward of residence | 5 values | 0% |
| `ward` | Ward of residence of those vaccinated | 30 values | 0% |
| `doses` | Doses given | Integer, 0 or more. Sums to exactly 4,290 on every day. | 0% |

## serosurvey

*An antibody survey of up to 600 contacts named by listed cases, each bled two to four weeks after their last contact with that case, before the extract. Antibodies appear about two weeks after infection, so a positive contact was infected whether or not they were ever ill enough to be investigated. The test's validation gives sensitivity 87.3% and specificity 98.9%.*

| Column | Description | Observed | Missing |
|---|---|---|---|
| `participant_id` | Survey participant | `S` plus four digits, unique | 0% |
| `contact_name` | Name of the contact tested | Matches `contacts.to`. **Personal data.** | 0% |
| `named_by` | Name of the notified case who named them | Matches `contacts.from`. **Personal data.** | 0% |
| `health_zone` | Health-Zone containing the naming case's ward | 5 values | 0% |
| `ward` | Ward of residence of the naming case | 29 of the 30 wards | 0% |
| `date_sampled` | Date the blood sample was taken | 25 March to 28 April; 14 to 28 days after last contact | 0% |
| `age` | Age in years | Integer | 0% |
| `sex` | Sex | `f`, `m` | 0% |
| `result` | Antibody test result (positive or negative) | 145 positive, 397 negative | 0% |

## alerts

*Alerts by date of alert and ward, before the extract. Investigated and validated counts are among alerts with that date of alert, even when investigation or validation happened later.*

| Column | Description | Observed | Missing |
|---|---|---|---|
| `date` | Date of alert | 2 March to 28 April, every day | 0% |
| `health_zone` | The health-zone | 5 values | 0% |
| `ward` | The ward | 30 values | 0% |
| `alerts` | Alerts with this date of alert | Integer. Total 118,543. | 0% |
| `investigated` | Of those alerts, investigated | Never more than `alerts`. Total 110,704. | 0% |
| `validated` | Of those alerts, validated | Never more than `investigated`. Total 64,182. | 0% |

## facilities

*The hospital of each ward, with the beds set aside for the outbreak. The hospital marked as referral also admits cases from elsewhere.*

| Column | Description | Observed | Missing |
|---|---|---|---|
| `hospital` | Hospital | 30 values, "{ward} Hospital" | 0% |
| `ward` | The ward it is in | 30 values | 0% |
| `type` | Referral or local | `referral` (Ilvelko only), `local` (29) | 0% |
| `beds` | Beds set aside for the outbreak | 4 to 242. Total 840. | 0% |
| `longitude` | Longitude (fictional) | Stored as text, for example `-0.02468`. Convert before use. | 0% |
| `latitude` | Latitude (fictional) | Stored as text | 0% |

## population

*Census population by ward and age group.*

| Column | Description | Observed | Missing |
|---|---|---|---|
| `ward` | The ward | 30 values | 0% |
| `age_group` | Age group in years | `0-4`, `5-14`, `15-64`, `65+` | 0% |
| `population` | Residents | Total 857,900 | 0% |

## mobility

*An estimate of how residents of each ward mix: the share of their contacts outside the household that are with residents of each ward.*

| Column | Description | Observed | Missing |
|---|---|---|---|
| `origin` | The ward of residence | 30 values | 0% |
| `destination` | The ward of the people contacted | 30 values | 0% |
| `share_of_contacts` | Share of contacts outside the household | 0 to 0.7691. Each origin's shares sum to 1. | 0% |

## Boundary files

| File | Property | Meaning |
|---|---|---|
| `areas.geojson` | `ward` | Ward name, matches the workbook |
| | `population` | Ward population, matches the `population` sheet totals |
| | `area_km2` | Area in km² |
| | `health_zone` | Health zone the ward belongs to |
| `health_zones.geojson` | `health_zone` | Health zone name |
| | `population` | Zone population |
| | `area_km2` | Area in km² |

More on the boundary files: [Geography](Geography.md).
