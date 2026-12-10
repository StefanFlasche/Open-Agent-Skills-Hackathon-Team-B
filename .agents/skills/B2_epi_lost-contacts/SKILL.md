---
name: B2_epi_lost-contacts
description: >-
  Counts contacts lost to follow-up, still under follow-up, unknown, and
  already cases, by ward and week. Writes a CSV. Use for lost contacts or
  contact follow-up.
---

# Lost contacts

Describe follow-up of named contacts. Do not write names.

## Inputs

- Sheet `contacts`: `status`, `ward`, `health_zone`, `date_first_contact`,
  `was_case`. Status values include `case`, `under_followup`,
  `lost_to_followup`, and `unknown`.
- Last day: 28 April 2026.

## Tools and resources

- R and `readxl`.

## Instructions

1. Count rows by `status`. The lost proportion is
   `lost_to_followup` / all contact rows. Give a Clopper-Pearson 95%
   interval. Also report unknown separately. Do not pool unknown into lost
   unless a second row is clearly labelled "lost or unknown".
2. Repeat by health zone and by ward of the naming case. Say that the ward
   is the naming case's ward.
3. By ISO week of `date_first_contact`, count lost and total contacts.
   Rows with no first-contact date are a missing-date row.
4. Check that rows with `was_case` true have status `case`. If not, count
   the disagreement. Do not silently recode.

## Outputs

- `outputs/descriptive-epi/lost-contacts/followup_status.csv`:
  `stratum_type`, `stratum`, `n`, `case`, `under_followup`,
  `lost_to_followup`, `unknown`, `lost_proportion`, `lost_low`, `lost_high`.
- `lost_contacts.md` with the overall lost proportion and interval.

## Success criteria

- Status counts sum to the number of contact rows.
- Unknown is not folded into lost in the primary proportion.
- No names are present.

## Limitations and human review

- Loss to follow-up can mean the person was not found, or that the record
  was never updated. A person should not treat the lost proportion as the
  share of contacts who were infected and missed.
