---
name: B2_epi_transmission-trees
description: >-
  Summarises contact-tracing links and chains without writing names.
  Writes aggregate CSVs and an anonymised edge list. Use for transmission
  trees, contact tracing, who infected whom, or chains of transmission.
---

# Transmission trees

The contacts sheet links a naming case to a named contact. Build the
network in memory, then export only aggregates and anonymised codes.

## Inputs

- Sheet `contacts`: `from`, `to`, `was_case`, `status`, `ward`,
  `date_first_contact`, `date_last_contact`.
- `linelist` `case_name` may be used only to match a contact to a case
  inside the session. Do not write any name to disk.
- Last day: 28 April 2026.

## Tools and resources

- R, `readxl`. `epicontacts` if it loads; otherwise `igraph` is not
  required. Base R graph summaries are acceptable if `epicontacts` fails.

## Instructions

1. One edge is one contact row, from the naming case to the contact.
   Replace every distinct name with a code `P0001`, `P0002`, in order of
   first appearance. Keep the crosswalk only in memory.
2. Report number of edges, number of naming cases, contacts per naming
   case (median, mean, maximum), and the proportion with `was_case` true.
   That proportion is a secondary attack proportion among named contacts,
   not a population attack rate.
3. Identify connected chains. Report the number of chains and the
   distribution of chain size (people, not edges). Do not draw a tree
   that is labelled with names.
4. Count edges with missing contact dates. Do not infer a direction in
   time when dates are missing.
5. Lost to follow-up is summarised by the lost-contacts skill. Mention the
   count here only if that file is absent.

## Outputs

- `outputs/descriptive-epi/transmission-trees/chain_summary.csv`: one row
  with `edges`, `naming_cases`, `median_contacts`, `mean_contacts`,
  `max_contacts`, `secondary_attack_proportion`, `chains`,
  `largest_chain_people`.
- `outputs/descriptive-epi/transmission-trees/edges_anonymised.csv`:
  `from_code`, `to_code`, `was_case`, `ward`, `date_first_contact`,
  `date_last_contact`. Codes only.
- `transmission_trees.md` stating that names were not saved.

## Success criteria

- No output cell contains a person name from `from` or `to`.
- Secondary attack proportion equals contacts who became cases divided by
  all contact rows.
- Chain size is defined in the report.

## Limitations and human review

- Named contacts are not a random sample of exposures. A person should not
  read the largest chain as the size of the outbreak.
