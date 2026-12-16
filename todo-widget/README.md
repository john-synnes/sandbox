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
- Widget (Tauri, macOS): not built yet. It will read `today.json` and mark tasks done in Monday.
