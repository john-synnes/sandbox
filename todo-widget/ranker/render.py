"""Render today.json as a short Markdown page: python render.py today.json > today.md"""
import json
import sys
from pathlib import Path


def line(x):
    link = f"[{x['name']}]({x['url']})" if x.get("url") else x["name"]
    return f"- {link} _({x['why']})_"


def render(d):
    out = [f"# To-do for {d['date']}", "", "## Today"]
    out += [line(x) for x in d["today"]] or ["- Nothing due."]
    if d["today_overflow"]:
        out += ["", f"**+{len(d['today_overflow'])} more due today:**"] + [line(x) for x in d["today_overflow"]]
    out += ["", "## This week"] + ([line(x) for x in d["week"]] or ["- Nothing flagged."])
    out += ["", f"## Admin ({len(d['admin'])} due this week)"] + [line(x) for x in d["admin"]]
    out += ["", f"_Parked: {d['parked_count']}_"]
    ch = d.get("changes")
    if ch:
        out += ["", f"_Since last run: {len(ch['completed'])} completed, {len(ch['new'])} new._"]
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    sys.stdout.write(render(json.loads(Path(sys.argv[1]).read_text())))
