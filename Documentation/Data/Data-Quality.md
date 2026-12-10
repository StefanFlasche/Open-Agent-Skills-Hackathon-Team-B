# Data Quality

What is wrong with the files, how much it matters, and what we propose to do about it. The brief warns: "Expect every file to need checking before analysis." That turned out to apply to the processed file too.

[[_TOC_]]

## Summary

| Issue | Where | Size | What to do |
|---|---|---|---|
| Duplicate records that are not exact copies | Line list, raw and processed | About 1,284 extra rows (2.4%) | De-duplicate with the staged rule below before any analysis |
| Cells blanked at random | Line list, raw and processed | About 5% of most columns | Report completeness; never read a blank as "no" |
| Headline counts cannot be reproduced exactly | Line list vs the brief | 1 record, 2 confirmed cases, 2 deaths | State our figures and note the difference |
| Formatting and coding errors | Raw line list only | Thousands of cells | Not our concern in Domain 4; the processed file has them fixed |
| No stable key across sheets | Whole workbook | | Link by name with care; expect about 6% of links to fail |

Only the **line list** has quality problems. The other seven data sheets and both boundary files are identical in the raw and processed folders, have no blanks apart from two columns in `contacts` where a blank has a meaning, and contain no duplicate rows.

## Duplicates

The processed line list has **52,957 rows**. The brief says the extract has **51,673 records**. The difference is duplicate rows.

The duplicates are hard to see because each copy was put through the random blanking separately. A pair looks like this (illustrative, not real rows):

| id | ward | age | date_onset | date_reporting | vaccination_status |
|---|---|---|---|---|---|
| 12345 | Lira | 12 | 2026-04-23 | 2026-04-24 | *(blank)* |
| 12345 | Lira | 12 | 2026-04-23 | 2026-04-24 | vaccinated |

Dropping exact duplicate rows removes only 482 of them and leaves about 800 in.

### Proposed rule

Two rows are the same record when all three conditions hold:

1. they share a **blocking key** from the list below;
2. they **agree on every column where both have a value**;
3. they have **at least 6 columns** where both have a value.

Merged records take the first non-blank value in each column, which also fills in some blanks.

| Stage | Blocking key | Pairs merged | Records remaining |
|---|---|---|---|
| Start | | | 52,957 |
| 1 | `id` | 486 | 52,471 |
| 2 | `case_name` + `ward` | 755 | 51,716 |
| 3 | `ward`, `case_type`, `age`, `sex`, `date_onset`, `date_reporting` | 34 | 51,682 |
| 4 | `ward`, `case_type`, `age`, `sex`, `date_onset`, `date_test` | 4 | 51,678 |
| 5 | `ward`, `case_type`, `age`, `date_reporting`, `date_test`, `date_outcome` | 3 | 51,675 |
| 6 | `ward`, `case_type`, `sex`, `date_onset`, `date_test`, `date_outcome` | 2 | 51,673 |
| 7 | `ward`, `case_type`, `age`, `sex`, `date_reporting`, `date_test` | 1 | 51,672 |

The result is 1,283 pairs and one triple. Every pair of rows that shares an `id` also passes the agreement test, so `id` is trustworthy where it is present.

> [!NOTE]
> Stages 3 to 7 exist for duplicates where both `id` and `case_name` are blank in one of the copies. They merge 44 pairs in total. A simpler rule using only stages 1 and 2 gives 51,716 records, which is 43 too many (0.08%). That may be an acceptable trade for a rule that is easier to explain.

### Reconciliation with the brief

| Figure | Brief | Rows as supplied | Exact de-duplication | Proposed rule |
|---|---|---|---|---|
| Records | 51,673 | 52,957 | 52,475 | **51,672** |
| Confirmed | 8,642 | 8,852 | 8,775 | **8,640** |
| Not a case | 41,103 | 42,133 | 41,748 | **41,104** |
| Suspected | 1,928 | 1,972 | 1,952 | **1,928** |
| Deaths among alerts not ruled out | 122 | 122 | 120 | **120** |

Two things to note:

- Our rule is within 1 record and 2 confirmed cases of the brief. We cannot tell from the data which pairs account for the difference.
- **Deaths come out at 120, not 122.** Counting rows as supplied also gives 122, but that count includes two deaths twice. The likely explanation for the shortfall is that two deaths had their `outcome` cell blanked, so they cannot be recovered from the file. A SitRep should report the figure it can support and say so.

## Blanks

The brief says the processed file has "blanks in the same cells as the raw file". We confirmed that: for every line list column, the blank cells are in the same positions in both files.

Three kinds of blank are mixed together:

| Kind | Columns | How to recognise it |
|---|---|---|
| **Has a meaning** | `date_test` (not tested yet), `date_admission` and `hospital` (not admitted), `outcome` and `date_outcome` (pending), `date_first_contact` and `date_last_contact` (no known source), `date_vaccination` (not vaccinated) | See the checks below |
| **Random** | `id`, `case_name`, `sex`, `age`, `date_onset`, `date_reporting`, and also the columns above | About 5.3% to 5.7% of each column |
| **Never blank** | `case_type`, `health_zone`, `ward` | |

Evidence that random blanking sits on top of meaningful blanks:

| Check | Result | Reading |
|---|---|---|
| `outcome` blank but `date_outcome` present | 2,206 records | The outcome is known to exist; the cell was blanked |
| `outcome` present but `date_outcome` blank | 2,193 records | Same, the other way round |
| `hospital` present but `date_admission` blank | 126 records | Admitted; date blanked |
| `date_admission` present but `hospital` blank | 0 records | `hospital` was not blanked at random |
| `date_test` blank and `case_type` not Suspected | 0 records | `date_test` was not blanked at random |
| `vaccination_status` blank | 4,078 records (7.9%) | A higher rate than other columns; reason unknown |

Consequences:

- **"Pending outcome" is overstated.** Of 10,929 records with a blank `outcome`, 2,206 have an outcome date, so they are not pending. For confirmed cases the same applies.
- **Use `hospital` to count admissions**, not `date_admission`.
- **Counts by onset date or reporting date leave out about 5% of records.** State the number with a missing date next to any curve.
- **Counts by age or sex have about 5.5% unknown.** Show "unknown" as its own row.

### Completeness after de-duplication

| Column | Missing, all records | Missing, confirmed cases |
|---|---|---|
| `id` | 5.7% | 5.5% |
| `case_name` | 5.5% | 5.8% |
| `sex` | 5.7% | 5.7% |
| `age` | 5.5% | 5.3% |
| `date_onset` | 5.3% | 5.4% |
| `date_reporting` | 5.7% | 5.7% |
| `date_test` | 3.7% | 0% |
| `hospital` | 95.8% | 84.8% |
| `outcome` | 21.2% | 43.6% |
| `vaccination_status` | 7.9% | 7.9% |

## Consistency checks that pass

In the processed, de-duplicated line list, none of these occur:

- onset after reporting; reporting after test; onset after admission; onset after outcome; admission after outcome;
- first contact after last contact; first contact with the source after own onset;
- a `vaccinated` record without a vaccination date, or the reverse;
- an age outside 1 to 90; a ward outside the 30; a ward in the wrong health zone.

Two patterns look odd but are plausible and should be left alone:

- **Outcome before reporting** in 9,105 records. Someone with a mild illness can recover before the alert is investigated.
- **Last contact with the source after own onset** in 363 records. People keep seeing each other after falling ill.

## Raw versus processed

For information; Domain 1 owns this (see [Data Management](../Data-Management.md)). Only the line list differs. The processed file corrects the following and leaves blanks and duplicates as they were.

| Column | Cells changed | Raw problem | Examples in raw |
|---|---|---|---|
| `id` | 1,455 | Stored as text with format noise and transposed digits | `ID-45718`, `405174.0`, `00450421`, trailing spaces; about 264 with two digits swapped |
| `case_name` | 2,066 | Single-character typing errors | One letter replaced in a first name or surname |
| `case_type` | 1,417 | 15 variant spellings | `negative`, `discarded`, `NOT A CASE`, `Not case`, `conf`, `Conf.`, `lab confirmed`, `susp`, `suspect` |
| `sex` | 37,529 | 18 variant codings | `F`, `Female`, `FEMALE`, `Woman`, `Feminin`, `f.`, `M`, `Male`, `Man`, `Masculin`, `m.`, trailing spaces |
| `age` | 1,507 | Text with units | `2 years`, `1y`, `8 yrs`, `4 ans` |
| `ward` | 761 | Two wards miscoded | `BARKO`, `barko`, `Bakro`, `TABAR`, `tabar`, `Taabr`, trailing spaces |
| `date_onset`, `date_reporting` | 492 and 1,096 | Onset and reporting swapped in 461 records; 599 reporting dates set to 16 April (looks like batch entry) | |
| `outcome` | 1,181 | Variant spellings | `RECOVERED`, `Discharged`, `recov`, `alive`, `Deceased`, `dead` |
| All dates except `date_vaccination` | | Stored as text in `yyyy-mm-dd` form | |

The raw file has 407 exact duplicate rows where the processed file has 482, because cleaning makes more copies identical.

> [!TIP]
> The raw file's reporting-date heap on 16 April (1,647 records that day against about 1,050 on neighbouring days) is a good test case for a Domain 1 skill. It does not affect us.

## Other things to know

- **Names are not unique.** 54 names belong to two different records each (different wards or dates). Linking contacts to cases by name can attach a contact to the wrong person.
- **`longitude` and `latitude` in `facilities` are stored as text.**
- **The population total is 857,900**, where the brief says 858,000. The brief's figure is rounded.
- **`contacts.ward` and `serosurvey.ward` are the naming case's ward**, not the contact's. Contacts have no ward of their own.
