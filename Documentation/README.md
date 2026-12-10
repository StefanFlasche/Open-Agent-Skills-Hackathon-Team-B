# Team B Wiki

Living wiki for Team B's SitRep reporting skill (Open Agent Skills Hackathon, Scenario B).

Start at [Home.md](Home.md).

## View it

From this folder (`Documentation/`):

```bash
npm run setup   # once: installs the viewer's two dependencies
npm run wiki    # serves the wiki at http://localhost:4400
```

Pages reload in the browser when you save a file. The pages are plain markdown, so they also read fine in VS Code preview or any git host.

## Layout

| Path | Purpose |
|---|---|
| `Home.md`, `Project/`, `Data/`, ... | Wiki pages. A page `X.md` with a folder `X/` is a parent page with sub-pages. |
| `.order` | Page order within a folder, one page name per line (Azure DevOps wiki convention). |
| `.attachments/` | Images and files linked from pages. |
| `_viewer/` | The local viewer (Node, no build step). |
| `_tools/` | The script that produced the data figures, and its output. |

Conventions and how to add a page: [Wiki-Guide.md](Wiki-Guide.md).
