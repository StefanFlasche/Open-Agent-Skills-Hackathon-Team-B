---
name: pii-redaction
description: Pipeline step after extraction. Scans the extracted CSV files (data-scenario-B/raw/extracted_files/<dataset>/) for columns that hold personally identifiable information, replaces them with keyed pseudonyms or blanks, adds a unique row key, and stores the original values in an encrypted vault in each dataset folder, with a report, a run log and a wiki entry listing the redacted fields. Geography and facility names are kept. Language-agnostic: the agent writes the script in R, Python or the user's preferred language from a bundled specification. Use when asked to find, flag, redact, mask, de-identify, pseudonymise or anonymise personal data, PII, names, phone numbers, addresses or IDs in data files, or to verify or decrypt a PII vault.
---

# PII redaction

Find the columns that hold personal data, replace their values so the files can be shared inside the team, and keep the originals in an encrypted vault that only the key holder can open. Names become tokens such as `PER-` plus 12 hex characters. The same name gets the same token in every file, so links between files (contacts named by cases, for example) still work.

The skill ships no code. [references/pii-spec.md](references/pii-spec.md) is the contract. You write the script from it in the language chosen in step 2, so that any language gives the same redacted files and tokens.

## Inputs
- Required: the extracted CSV files. Default `data-scenario-B/raw/extracted_files/` (every dataset folder in it). Run the `data-extraction-skill` first if the folder is missing.
- Optional: the language for the script; a key file path (default `~/.pii-vault/<project folder name>.key`); a person's decisions in `_pii_columns.csv`.

## Tools and resources
- [references/pii-spec.md](references/pii-spec.md): classes, detection rules, tokens, row key, vault format, outputs and conformance. **Read all of it before writing or changing a script.**
- [references/language-notes.md](references/language-notes.md): libraries and traps, including cryptography traps. Read the part for the chosen language.
- [references/wiki-rules.md](references/wiki-rules.md): how to write to the project wiki.
- A language runtime with HMAC-SHA256, AES-256-CBC, zlib, base64, JSON and a secure random generator. Install nothing without the user's agreement.

## Instructions
1. **Locate the project root** (the folder with `data-scenario-B/`) and work from it. Check that the extracted CSVs exist. If not, tell the user to run the extraction step first.
2. **Choose the language.** First match wins:
   1. the language the user named;
   2. the language of an existing `scripts/redact_pii.*`;
   3. the language of an existing `scripts/extract_workbook.*`, so the pipeline stays in one language;
   4. a language whose libraries are installed (see the language notes);
   5. otherwise ask the user, saying what is installed.
3. **Check the runtime and libraries.** If something is missing, stop and tell the user what to install.
4. **Create or reuse the script** at `scripts/redact_pii.<ext>`. Reuse it unchanged if its header names spec version 1.0. Otherwise write it from the specification, with the header of spec section 15.
5. **Scan first:** run the `scan` mode. Read `_pii_columns.csv` and the report yourself. You may look at values to judge a column, but never quote them to the user. Show the user the columns to redact and anything of low confidence, as names and counts.
   - Geography and facility (country, province, district, health zone, ward, hospital, facility coordinates) are kept. Personal addresses, phone numbers, e-mails, names and ID numbers are redacted.
   - If the user changes a decision, write it into `_pii_columns.csv` (class, action, and their name in `decided_by`), then scan again.
6. **Redact:** run the `redact` mode. On the first run it creates the key outside the project. Tell the user where it is, its key id, and that **without the key the vault cannot be opened**, so it must be backed up and never committed or shared with the data.
7. **Verify:** run the `verify` mode. It must pass. If you wrote or changed the script in this run, also run the conformance checks of spec section 16. Fix the script, not the outputs, and rerun.
8. **Update the wiki.** If `Documentation/Wiki-Guide.md` exists, follow [references/wiki-rules.md](references/wiki-rules.md): paste each new `_pii_wiki_entry.md` as the first subsection of the "PII redaction log" section. It must list the redacted fields.
9. **Report to the user**, briefly:
   - one line per dataset: status, files and columns redacted, cells, vault entries;
   - the redacted fields, and the fields kept as geography, facility or quasi-identifiers;
   - everything under "Needs attention" in the report, in plain words;
   - where the redacted files, vault, report, key and script are, and the commands to verify and decrypt.

   Counts and names of files and columns only. Never quote a cell value or a token.

## Outputs
In each dataset folder:
- the data files, redacted in place, each with a `pii_key` first column if it had a redacted column;
- `_pii_vault.enc.json`: the encrypted originals, with the row key of each value;
- `_pii_columns.csv`: one row per column with its class, action and evidence (no values);
- `_pii_report.md`: what was found, what was redacted, and what needs a person;
- `_pii_wiki_entry.md`: the entry pasted into the wiki.

Also `_pii_redaction_log.csv` in `extracted_files/`, the script in `scripts/`, the key in `~/.pii-vault/`, and the wiki entry in `Documentation/Wiki-Guide.md`.

## Success criteria
- `verify` passes, and `decrypt` restores files byte-identical to the extracted CSVs.
- No original value of a redacted column remains in the dataset folder outside the vault.
- The same name gets the same token in every file, so name links between files still join.
- Running `redact` again on a redacted folder reports `unchanged` and rewrites nothing.
- No cell value or token appears in the report, columns file, run log, wiki entry or summary.

## Limitations and human review
- **This is pseudonymisation, not anonymisation.** Anyone with the key can reverse it, and the kept quasi-identifiers (age, sex, ward, dates) can still single out a person. Do not share row-level redacted files outside the team without a person checking the risk.
- Detection works on column headers, the data dictionary and value patterns. A name typed into an unexpected column is caught only when it matches a value from a redacted column (leak check). Free text inside kept columns is not scrubbed: hits are reported, not removed.
- Tokens match only exact values after normalisation (spacing and case). Misspelt names get different tokens, so fuzzy matching between files must be done before redaction or by the key holder.
- Re-extracting with `--force` rewrites the CSVs with personal data. Run `redact` again straight after.
- The raw workbook in `data-scenario-B/raw/` is not changed and still holds the personal data.
- **Before the redacted files are used or shared, a person must review** the report's "Needs attention" list, every low-confidence classification and the decision on record identifiers, and must decide who holds the key.
