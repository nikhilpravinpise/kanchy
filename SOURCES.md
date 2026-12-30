# Where everything comes from

Third-party code, copied at these commits. It runs with your user rights, so read the diff before moving to a newer one.

| In this repo | From | Commit | Licence |
| --- | --- | --- | --- |
| `mods/factory-*`, `themes/factory.json`, `layouts/aura.svg`, the base of `layouts/aura.json` | [realtonypark/herdr-factory](https://github.com/realtonypark/herdr-factory) | `e87c964` | [MIT](licenses/herdr-factory/LICENSE) |
| `mods/agent-usage`, `editor-links`, `file-editor`, `file-explorer`, `git-diff`, `git-panel`, `go-to`, `go-to-file`, `project-search` | [stefanoginella/herdr-powertools](https://github.com/stefanoginella/herdr-powertools) | `ac48316` | [Apache-2.0](licenses/herdr-powertools/LICENSE), [NOTICE](licenses/herdr-powertools/NOTICE) |
| `mods/quick-actions` | [dougcunha/herdr-mods](https://github.com/dougcunha/herdr-mods), as shipped in Power Tools | `ac48316` | [MIT](mods/quick-actions/LICENSE) |
| `mods/preview` | [gsydler/herdr-cria](https://github.com/gsydler/herdr-cria), its `cria-file-preview` | `382ec64` | [Apache-2.0](licenses/herdr-cria/LICENSE) |
| `mods/t3-inbox` | [JinJieBeWater/herdr-t3-inbox](https://github.com/JinJieBeWater/herdr-t3-inbox) | `cb0282d` | [Apache-2.0](licenses/herdr-t3-inbox/LICENSE) |
| `mods/aura-dock/now-playing.ps1` (adapted) | [jccidc/hatchery-for-herdr](https://github.com/jccidc/hatchery-for-herdr) | `40356bf` | [MIT](licenses/hatchery-for-herdr/LICENSE) |
| file type icons in `mods/file-explorer/icons` | Material Icon Theme | with Power Tools | [MIT](mods/file-explorer/icons/LICENSE) |
| line icons in several mods | Lucide | with the mods above | [ISC](licenses/lucide/LICENSE) |

`file-explorer` started as Herdr's own `files` mod; the Power Tools NOTICE says so. The rest of `aura-dock`, and `install.py`, `resume/` and `tests/`, are Kanchy's own, under the [MIT licence](LICENSE).

## What was changed

Every changed file says so in its first line (`CHANGED for Kanchy`), except the JSON files, which cannot hold a comment.

- **`layouts/aura.json`**: Factory's layout with the Power Tools panels, the usage meter, the Sessions/Inbox switch and the music strip added. Pane headers always show, because one that appears on hover covers a pane's own toolbar.
- **`factory-sidebar`**: "Agents" opens the `aura-dock` agents window, and clicking "Workstreams" folds the list. The footer circle takes a photo (`avatar.js`, `avatar.ps1`).
- **`file-editor`**: a PDF opens in its own `preview` tab.
- **`preview`**: renamed from `cria-file-preview`, because the pane header shows the folder's name.
- **`t3-inbox`**: runs `sh` through Git's copy, since Windows has none (`sh.js` is a copy of the one in Power Tools' `go-to-file`, Apache-2.0); does not dock a second sidebar ([note](mods/t3-inbox/CHANGES.md)).
- **`agent-usage`**: the sidebar bars are the 5-hour windows, and the line below them is Claude's forecast. Weekly figures stay in the dialog.

Upstream tests, type files and editor settings were left out. Line endings are LF throughout.
