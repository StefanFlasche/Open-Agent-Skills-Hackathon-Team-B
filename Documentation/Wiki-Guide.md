# Wiki Guide

How to view, edit and extend this wiki.

## Viewing

From the `Documentation` folder of the hackathon repository:

```bash
npm run setup   # once
npm run wiki    # http://localhost:4400
```

To use another port: `node _viewer/server.mjs --port 4500`.

The viewer gives you a sidebar, search (press `/`), an "On this page" list, and live reload when a file is saved. It only listens on your own machine.

The pages are plain markdown. They also render in VS Code preview and on any git host, so the viewer is a convenience and not a requirement.

## Conventions

The wiki follows Azure DevOps wiki conventions so it can be published there (or anywhere else) without rework.

| Convention | Rule |
|---|---|
| File names | Words joined by hyphens: `Data-Quality.md` shows as "Data Quality". |
| Sub-pages | A page `Data.md` plus a folder `Data/` makes "Data" a parent page. Sub-pages go in the folder. |
| Page order | Each folder has a `.order` file listing page names (no `.md`), one per line. Pages not listed appear after the listed ones, alphabetically. |
| Links | Relative markdown links including `.md`, for example `[Line List](Data/Line-List.md)`. |
| Images | Put files in `.attachments/` and link with a path from the page, for example `![curve](../.attachments/epi-curve.png)`. |
| Diagrams | Mermaid, in the Azure DevOps form: a line `::: mermaid`, the diagram, then a line `:::`. The viewer also accepts fenced `mermaid` code blocks. |
| Contents list | A line containing only `[[_TOC_]]` inserts the page's headings. |
| Callouts | `> [!NOTE]`, `> [!TIP]`, `> [!IMPORTANT]`, `> [!WARNING]`, `> [!CAUTION]` at the start of a quote block. |

Folders starting with `_` or `.` are not treated as pages.

## Adding a page

1. Create the markdown file in the right folder, named with hyphens.
2. Add its name to that folder's `.order` file where you want it to appear.
3. Link to it from the parent page.

Links to pages that do not exist yet are shown in red with a dotted underline, so missing pages are easy to spot.

## Keeping it living

- **Change the page when the fact changes.** If a decision is made in conversation, put it in the [Decision Log](Project/Decision-Log.md) the same day.
- **Mark the status of what you write.** Use "Decided", "Proposed" or "Open" so readers know how much weight to put on it.
- **Move answered questions.** When an [Open Question](Project/Open-Questions.md) is settled, record the answer in the Decision Log and remove the question.
- **Date anything that will age.** Figures carry the date of the data extract; plans carry the date they were written.
- **Say where numbers come from.** Data figures should be reproducible with `_tools/profile_data.py` (see below) or state how they were calculated.

## Regenerating the data figures

Every number in the [Data](Data.md) section comes from one script:

```bash
python3 -I _tools/profile_data.py ../data-scenario-B > _tools/profile_output.txt
```

Run it from the `Documentation` folder. It needs `pandas` and `openpyxl`. It reads the workbooks and writes nothing to the data folder. The saved output, `_tools/profile_output.txt`, is the reference for the figures quoted in the wiki. It contains no names or record identifiers.

If the data changes, rerun the script, compare the output with the saved copy, and update the pages that quote the changed figures.

## No personal data in the wiki

The line list, contacts and serosurvey sheets contain names. They are fictional, but the brief says to treat them as real personal data. Do not paste rows, names or record identifiers into wiki pages. Aggregated counts are fine.
