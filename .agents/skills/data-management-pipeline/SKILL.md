---
name: data-management-pipeline
description: Runs the data management skills in order on a raw dataset, from
  aims and data dictionary through cleaning, deduplication and validation to
  export. Agrees the settings with the user first (language, output formats,
  optional steps), stops for confirmation where a person must decide, and
  ends with a summary of what was changed and what is unresolved. Use when
  the user asks to clean or prepare a whole dataset for analysis, or to run
  the data management pipeline. Not for a single step such as finding
  duplicates or exporting files.
---

# Data management pipeline

Coordinates the data management skills so that a raw dataset becomes one
that analyses can depend on, with a record of what was done. This skill
contains no cleaning logic of its own: each step is carried out by following
that step's own skill.

## Inputs

- Required: the raw dataset (a workbook or a set of files).
- Optional:
  - A briefing or description of what the data is for.
  - An existing data dictionary.
  - Settings from an earlier run (`outputs/00_pipeline/settings.json`).

## Tools and resources

- The step skills, each in its own folder next to this one
  (`../{skill-name}/SKILL.md`). Read a step's skill when you reach that step,
  not before.
- Nothing is installed by this skill. A step skill asks before installing
  what it needs.

## Steps

| # | Step | Skill | Changes data? | Optional |
|---|---|---|---|---|
| 0 | Aims and requirements | `picot-aims` | No | No |
| 1 | Split into one file per table, with the links between them | `data-extraction-skill` | No | No |
| 2 | Data dictionary and value mappings | `data-mapping-configs` | No | No |
| 3 | Cleaning | to be named | Yes | No |
| 4 | Deduplication | `deduplicate-records` | Yes | No |
| 5 | Personal data: anonymisation | to be named | Yes | Yes |
| 6 | Linked data | to be named | No | Yes |
| 7 | Validation and checks | to be named | No | No |
| 8 | Export | `export-data` | No | No |

## Instructions

1. **Look for an earlier run.** If `outputs/00_pipeline/settings.json`
   exists, show the user its settings and the status of each step, and ask
   whether to continue from the first unfinished step or start again. Do not
   repeat a finished step unless asked.

2. **Agree the settings** in one short exchange before any step runs. Ask
   only for what the user has not already said:
   - where the raw data is, and whether there is a briefing or a data
     dictionary;
   - the programming language: R or Python;
   - the output format or formats: CSV, Excel workbook, Parquet, or another;
   - which optional steps to include (see the table);
   - the output folder, if not `outputs/`.

   Repeat the settings back and wait for the user to confirm them.

3. **Record the settings** in `outputs/00_pipeline/settings.json` with the
   keys `data`, `briefing`, `data_dictionary`, `language`, `formats`,
   `optional_steps`, `output_folder` and `confirmed_on`. The step skills read
   the language and formats from this file.

4. **Start the transformation log** at
   `outputs/00_pipeline/transformation_log.md` with the settings as its
   first entry.

5. **Run the steps in the order of the table.** For each step:
   - Tell the user in one line which step is starting.
   - Read that step's skill and follow it as written. Do not shorten it,
     and do not do the step's work in any other way.
   - Pass it the output of the previous data-changing step as its input,
     never the raw data again once a later version exists.
   - Let the step skill's own questions and stops reach the user. Do not
     answer them on the user's behalf.
   - When the step ends, check that the outputs its skill promises exist,
     then add an entry to the transformation log: step, status (done,
     skipped or stopped), what it decided or changed in one to three lines,
     rows affected, and its output files.

6. **Stop for the user at these points**, in addition to any stop a step
   skill raises:
   - after step 2: the data dictionary and value mappings must be confirmed
     by a person before any step changes data;
   - before step 5, if it was chosen: confirm which columns are treated as
     personal data;
   - before step 8: show the results of step 7 and ask whether to export.

7. **If a step's skill is not installed**, say so, and ask the user whether
   to skip the step or stop the pipeline. Record the answer in the log. Never
   improvise a missing step.

8. **If a step fails or stops**, do not continue to later steps. Report what
   stopped it and what is needed to continue, and record it in the log.

9. **Close with a summary**, written to
   `outputs/00_pipeline/pipeline_summary.md` and shown to the user:
   - a table of the steps with their status;
   - what was changed, with counts, taken from the step outputs;
   - what could not be resolved and is left for a person;
   - where the final files and the transformation log are.

**Personal data.** Do not print names or identifiers in the chat, the log or
the summary.

**Source files.** No step may modify the raw data. If a step skill would,
stop and tell the user.

## Outputs

In `outputs/00_pipeline/`:

- `settings.json`: the confirmed settings.
- `transformation_log.md`: one entry per step, in order.
- `pipeline_summary.md`: the closing summary.

Each step writes its own outputs to its own numbered folder, as its skill
describes.

## Success criteria

- The settings file exists, and the user confirmed the settings before any
  step ran.
- Every step in the table has a status in the transformation log: done,
  skipped with a reason, or stopped with a reason.
- No step that changes data ran before the data dictionary was confirmed,
  and each step used the previous step's output as input.
- The raw data is unchanged.
- The summary names the final files and lists what is unresolved.

## Limitations and human review

- The pipeline is only as good as its steps. This skill checks that each
  step's outputs exist, not that they are correct.
- The order of steps is fixed. A dataset that needs a different order must be
  run step by step with the individual skills.
- A person must read the unresolved items in the summary before the data is
  used.


## Assumptions Checklist
Record all pipeline assumptions (with `origin`, `handling`, `impact_if_violated`, `reviewer_check`, and `status`) in `transformation_log.md` or `assumptions_checklist.md` and verify:
- [ ] **Step ordering & contract fidelity (`origin: Analyst choice`)**: Fixed step sequence is valid for this dataset and each step's output contract matches the next step's expected inputs (`handling: Sensitivity`).
- [ ] **Pipeline track consistency (`origin: Analyst choice`)**: Modular CSV pipeline (`deduplicate-records` + `pii-redaction`) and Z3 workbook cleaning pipeline (`dq-data-clean`) are not mixed incompatibly (`handling: Limitation`).
- [ ] **Raw-file immutability (`origin: Operational`)**: Raw source exports are never mutated in place (`handling: Sensitivity`).
- [ ] **Human gate approvals (`origin: Operational`)**: Every dictionary ambiguity, PII decision, and validation readiness gate was explicitly confirmed by a person (`handling: Limitation`).
