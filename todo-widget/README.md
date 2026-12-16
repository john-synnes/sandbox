# Desktop to-do widget

A small Mac widget that shows only the tasks that matter, fed by a daily ranking run over Monday.

## Rules

| Section | What goes in | Cap |
|---|---|---|
| Today | Due today or overdue. Overflow shows as "+N more due today", never hidden. | 5 shown |
| This week | Deadline within 7 days first, then High/Critical or revenue-moving work. | 8 |
| Admin | Timesheets, Pleo, Harvest, write-downs, holiday, recurring approvals. One count line. | none |
| Parked | Everything else, including tasks >7 days overdue and untouched, or untouched 21 days with no deadline. | count only |

Tune keywords, caps and thresholds in `ranker/config.json`.

## Parts

- `ranker/` ranking and rendering (Python, stdlib only). Tests: `cd ranker && python3 -m unittest`.
- `DAILY_RUN.md` what the scheduled run does.
- Output lives in the private repo `john-synnes/todo-widget-data`, because task names are confidential and this repo is public.
- `app/` the widget "Today" (Tauri, macOS). Pinned to the desktop behind your windows, with a menu-bar icon
  (show/hide, refresh, settings, quit). Reads `today.json` from the data repo every 30 minutes and ticks
  tasks off in Monday. GitHub Actions builds a universal `.dmg` on every change.

## Install the widget

1. Download `Today-macOS` from the latest run of "Build Today widget (macOS)" under Actions, unzip, open the `.dmg`, drag Today to Applications.
2. The app is unsigned, so clear the download flag once: `xattr -dr com.apple.quarantine /Applications/Today.app`
3. Open Today, then add two tokens in Settings (gear icon):
   - GitHub: a fine-grained personal access token with access to `todo-widget-data` only, permission Contents: read-only.
   - Monday: your personal API token from the Developer Center.
4. Drag the widget by its date to where you want it. It remembers its position.
