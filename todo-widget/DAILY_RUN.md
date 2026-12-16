# Daily run

A scheduled Claude task runs this every weekday at 08:07 Europe/Copenhagen, after the morning
automation has added the day's new tasks (around 07:48).

1. Fetch every open item assigned to monday user 73592677:
   - board 1254451855 "To Do List (Personal)": filter `project_owner` = person-73592677,
     `project_status` not Done. Columns: `project_status`, `priority`, `date` (deadline).
   - board 1835209899 "Review, Plan & Approve": same filter. Deadline column `date_mkngwd1t`.
   - other boards: search items with personIds [73592677] updated in the last 30 days.
     Skip the boards listed in `ranker/config.json` `excluded_boards` (project-level boards, not tasks).
2. Write them to `items.json` in the shape described at the top of `ranker/rank.py`.
3. Run the ranker against yesterday's output and render it:
   ```
   python3 ranker/rank.py items.json --today YYYY-MM-DD --previous ../todo-widget-data/today.json > today.json
   python3 ranker/render.py today.json > today.md
   ```
4. Commit `today.json` and `today.md` to the private repo `john-synnes/todo-widget-data` on `main`.
   Never commit task data to the public sandbox repo.

The run only reads from Monday. It never changes a task.
