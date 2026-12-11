# Wiki Conventions & Traps Solved

Reference guide for publishing analytical skill outputs into an Azure DevOps–style markdown wiki served by `_viewer/server.mjs` and `_viewer/index.html`.

---

## 1. Azure DevOps Wiki & Viewer Layout Rules

| Convention | Rule |
|---|---|
| **File naming** | Hyphenated words only: `Outbreak-Forecast.md` renders as "Outbreak Forecast" in the sidebar. No spaces or underscores. |
| **Parent-child hierarchy** | A page `Analyses.md` with a sibling folder `Analyses/` creates an expandable parent node in the sidebar. |
| **Page ordering** | Each folder has a `.order` file listing page/folder basenames (no `.md`), one per line. Unlisted pages appear alphabetically after listed ones. |
| **Attachments** | Store images (`.png`, `.jpg`, `.svg`, `.webp`, `.pdf`) and aggregate `.csv` files under `.attachments/<slug>/`. The viewer serves them at `/files/.attachments/<slug>/...` while skipping `.attachments/` from the page sidebar. |
| **Internal links** | Relative markdown links including `.md` (e.g., `[Outbreak Forecast](Analyses/Outbreak-Forecast.md)`). Broken targets render in red with a dotted underline (`a.missing`). |
| **Inline TOC** | A standalone line `[[_TOC_]]` inserts a clickable table of contents. |
| **Callouts** | `> [!NOTE]`, `> [!TIP]`, `> [!IMPORTANT]`, `> [!WARNING]`, `> [!CAUTION]` at the top of a blockquote render as styled alert boxes. |
| **Mermaid diagrams** | Use Azure DevOps syntax `::: mermaid` ... `:::` (or fenced `mermaid` code blocks). |

---

## 2. Real Traps Discovered & Solved

### Trap 1: No MathJax / KaTeX in the Local Wiki Viewer
The local viewer (`_viewer/index.html`) loads `marked.js` and `mermaid.js`, **not** MathJax or KaTeX. Any raw inline LaTeX copied straight from an analytical report (such as `$R_t = 1.36$`, `$\rho = 40.1\%$`, `$\ge 18$`, `$p = 0.33$`) renders literally with dollar signs in the browser.
- **Fix**: `publish_to_wiki.mjs` deterministically converts inline LaTeX math spans (outside fenced code blocks and inline backtick spans) into clean Unicode/Markdown (`Rt = 1.36`, `ρ = 40.1%`, `≥ 18`, `*p* = 0.33`, `×`, `∈`, `→`, `≤`) while preserving plain currency amounts like `$100`.
- **Enforcement**: Criterion **W6** in `check_wiki.mjs` fails if any raw `$...$` LaTeX math leaks into managed wiki pages.

### Trap 2: Link & LaTeX Linters Flagging Inline Code Examples
Documentation pages (like `Wiki-Guide.md`) often show markdown syntax examples inside inline backticks, e.g., `` `![curve](../.attachments/epi-curve.png)` ``. A naive regex linter that strips only fenced code blocks (` ```...``` `) will falsely report those examples as broken attachment links.
- **Fix**: Both `publish_to_wiki.mjs` and `check_wiki.mjs` strip **fenced code blocks AND inline backtick spans** before scanning for markdown links, attachment references, or LaTeX math.

### Trap 3: Attachment Relative Path Depth
The viewer resolves relative attachment paths from the current page's directory (`resolve(target, page)`):
- From a root page (`Analyses.md`, depth 0): `.attachments/<slug>/file.png`
- From a level-1 sub-page (`Analyses/Outbreak-Forecast.md`, depth 1): `../.attachments/<slug>/file.png`
- From a level-2 sub-page (`Analyses/Sub/Page.md`, depth 2): `../../.attachments/<slug>/file.png`
- **Fix**: `publish_to_wiki.mjs` computes `relPrefix = '../'.repeat(depth)` automatically from `--section` depth and rewrites `figures/...` and `outputs/...` links accordingly.

### Trap 4: Non-Destructive, Idempotent Re-Publishing
Re-running a skill after updating data or parameters must update the wiki cleanly without duplicating `.order` entries, duplicating rows in `Home.md` or `Skill.md`, or wiping out manually edited team prose.
- **Fix**:
  - `.order` updates deduplicate and only append missing entries.
  - Parent hub pages (`Analyses.md`) isolate the auto-generated table between `<!-- wiki-publisher:start -->` and `<!-- wiki-publisher:end -->`, upserting each page row by page key and sorting by `<Section>/.order`.
  - `Home.md` and `Skill.md` are updated strictly append-if-missing: if a link to `<Section>.md` or `Skill/Available-Skills.md` already exists, those files are left untouched.

### Trap 5: Personal Data Leakage into `.attachments/`
Analytical workspaces sit alongside processed surveillance datasets (Excel, CSV, Parquet, SQLite, JSON, etc.) containing fictional names (`case_name`, `contact_name`, `named_by`, `from`, `to`) and record `id`s that must be treated as real PII.
- **Fix**: `publish_to_wiki.mjs` runs a hard pre-flight PII scan over every CSV header in `--outputs-dir` and the report markdown before copying a single byte. `check_wiki.mjs` (**W7**) re-verifies all `.attachments/*.csv` headers, managed `.md` pages, and (when `--pii-wordlist` is passed) exact string matching against sampled personal identifiers.
