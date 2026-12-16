import unittest
from datetime import date

from rank import classify, rank

TODAY = date(2026, 12, 16)


def item(name, deadline=None, priority="Medium", updated="2026-12-15T06:00:00Z", board="1254451855", status="To Do", id_=None):
    return {"id": id_ or name, "name": name, "deadline": deadline, "priority": priority,
            "updated_at": updated, "board_id": board, "status": status}


class Rules(unittest.TestCase):
    def test_due_today_goes_to_today(self):
        self.assertEqual(classify(item("ClientA: Reschedule monthly", "2026-12-16"), TODAY)[0], "today")

    def test_long_overdue_untouched_is_parked(self):
        self.assertEqual(classify(item("ClientB: plan", "2026-11-03", updated="2026-11-17T00:00:00Z"), TODAY)[0], "parked")

    def test_admin_collapses(self):
        self.assertEqual(classify(item("Team: Approve W50 timesheets", "2026-12-17", "High"), TODAY)[0], "admin")

    def test_revenue_without_deadline_is_week(self):
        self.assertEqual(classify(item("ClientA: Update retainer contract", None, "High"), TODAY)[0], "week")

    def test_medium_no_deadline_is_parked(self):
        self.assertEqual(classify(item("Team: Book retro slot"), TODAY)[0], "parked")

    def test_today_overflow_is_kept_not_hidden(self):
        items = [item(f"Client{i}: task", "2026-12-16", id_=str(i)) for i in range(8)]
        out = rank(items, TODAY)
        self.assertEqual(len(out["today"]), 5)
        self.assertEqual(len(out["today_overflow"]), 3)

    def test_week_cap_and_parked_count(self):
        items = [item(f"C{i}: proposal", None, "High", id_=str(i)) for i in range(12)]
        out = rank(items, TODAY)
        self.assertEqual(len(out["week"]), 8)
        self.assertEqual(out["parked_count"], 4)

    def test_changes_detected(self):
        prev = {"open_ids": ["a", "b"], "today": [{"id": "a", "name": "A task"}]}
        out = rank([item("B task", id_="b"), item("C task", id_="c")], TODAY, prev)
        self.assertEqual(out["changes"], {"completed": ["A task"], "new": ["C task"]})

    def test_dated_week_item_beats_undated(self):
        dated = classify(item("ClientC: Agree trial plan", "2026-12-22"), TODAY)
        undated = classify(item("ClientA: Update retainer contract", None, "High"), TODAY)
        self.assertGreater(dated[1], undated[1])

    def test_done_excluded(self):
        self.assertEqual(rank([item("X", status="Done")], TODAY)["open_ids"], [])


if __name__ == "__main__":
    unittest.main()
