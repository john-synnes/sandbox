"""Rank open Monday tasks into Today / This week / Admin / Parked.

Usage: python rank.py items.json --today 2026-12-16 [--previous data/today.json] > data/today.json

items.json: {"fetched_at": str, "items": [{"id", "name", "board_id", "board_name",
             "status", "priority", "deadline" (YYYY-MM-DD or null),
             "created_at", "updated_at", "url"}]}
"""
import argparse
import json
import sys
from datetime import date, datetime
from pathlib import Path

CONFIG = json.loads((Path(__file__).parent / "config.json").read_text())


def _date(value):
    if not value:
        return None
    return datetime.fromisoformat(value.replace("Z", "+00:00")).date() if "T" in value else date.fromisoformat(value[:10])


def _has_any(text, words):
    text = text.lower()
    return any(w in text for w in words)


def classify(item, today, cfg=CONFIG):
    """Return (bucket, score, reason) for one open item. bucket: today|week|admin|parked."""
    name = item["name"]
    deadline = _date(item.get("deadline"))
    updated = _date(item.get("updated_at")) or _date(item.get("created_at")) or today
    idle_days = (today - updated).days
    priority = (item.get("priority") or "").lower().split()[0] if item.get("priority") else ""
    high = priority in ("critical", "high")
    is_admin = str(item.get("board_id")) in cfg["admin_boards"] or _has_any(name, cfg["admin_keywords"])
    is_internal = any(name.startswith(p) for p in cfg["internal_prefixes"])
    is_revenue = _has_any(name, cfg["revenue_keywords"])
    days_left = (deadline - today).days if deadline else None
    horizon = cfg["week_horizon_days"]

    # Stale: long overdue or long untouched with no deadline. Hidden, never changed in Monday.
    if days_left is not None and days_left < -cfg["stale_overdue_days"] and idle_days > cfg["stale_overdue_days"]:
        return "parked", 0, f"{-days_left} days overdue, untouched {idle_days} days"
    if days_left is None and idle_days > cfg["stale_no_deadline_days"]:
        return "parked", 0, f"no deadline, untouched {idle_days} days"

    if is_admin:
        if days_left is not None and days_left <= horizon:
            return "admin", -days_left, "admin due this week" if days_left >= 0 else "admin overdue"
        return "parked", 0, "admin without a deadline this week"

    score = CONFIG["priority_points"].get(priority, 5)
    score += 25 if is_revenue else 0
    score += 0 if is_internal else 15
    if days_left is not None:
        score += max(0, 20 - 2 * max(days_left, 0))
    score += 5 if idle_days <= 3 else 0

    if days_left is not None and days_left <= 0:
        why = "due today" if days_left == 0 else f"{-days_left} day{'s' if days_left < -1 else ''} overdue"
        return "today", score + 100, why
    if days_left is not None and days_left <= horizon:
        # A real deadline this week outranks undated work.
        return "week", score + 50, f"due {deadline.strftime('%a %d %b')}"
    if high or is_revenue:
        reasons = [r for r, on in (("high priority", high), ("moves revenue", is_revenue)) if on]
        return "week", score, ", ".join(reasons)
    return "parked", score, "medium/low, no deadline this week"


def rank(items, today, previous=None, cfg=CONFIG):
    open_items = [
        i for i in items
        if (i.get("status") or "").lower() not in cfg["done_statuses"]
        and str(i.get("board_id")) not in cfg["excluded_boards"]
    ]
    buckets = {"today": [], "week": [], "admin": [], "parked": []}
    for item in open_items:
        bucket, score, why = classify(item, today, cfg)
        buckets[bucket].append({
            "id": str(item["id"]), "name": item["name"], "url": item.get("url"),
            "board": item.get("board_name"), "board_id": str(item.get("board_id") or ""), "deadline": item.get("deadline"),
            "priority": item.get("priority"), "why": why, "score": score,
        })
    for b in buckets.values():
        b.sort(key=lambda x: (-x["score"], x["deadline"] or "9999"))

    caps = cfg["caps"]
    week_overflow = buckets["week"][caps["week"]:]
    out = {
        "date": today.isoformat(),
        "today": buckets["today"][:caps["today"]],
        "today_overflow": buckets["today"][caps["today"]:],  # never hidden: widget shows "+N more due today"
        "week": buckets["week"][:caps["week"]],
        "admin": buckets["admin"],
        "parked_count": len(buckets["parked"]) + len(week_overflow),
        "open_ids": sorted(str(i["id"]) for i in open_items),
    }
    if previous:
        before = set(previous.get("open_ids", []))
        now = set(out["open_ids"])
        names = {str(i["id"]): i["name"] for i in items}
        prev_names = {x["id"]: x["name"] for k in ("today", "today_overflow", "week", "admin") for x in previous.get(k, [])}
        out["changes"] = {
            "completed": sorted(prev_names.get(i, names.get(i, i)) for i in before - now),
            "new": sorted(names.get(i, i) for i in now - before),
        }
    return out


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("items")
    p.add_argument("--today", required=True)
    p.add_argument("--previous")
    a = p.parse_args(argv)
    items = json.loads(Path(a.items).read_text())["items"]
    previous = json.loads(Path(a.previous).read_text()) if a.previous and Path(a.previous).exists() else None
    json.dump(rank(items, date.fromisoformat(a.today), previous), sys.stdout, indent=2, ensure_ascii=False)
    sys.stdout.write("\n")


if __name__ == "__main__":
    main()
