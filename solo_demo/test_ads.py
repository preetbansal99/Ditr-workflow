"""Local campaign reporting tests; never connect to an ad account."""
import sqlite3
import unittest
from unittest.mock import patch

if __package__:
    from . import ads
else:
    import ads


class AdsTests(unittest.TestCase):
    def setUp(self):
        db = self.db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        today = patch.object(ads, "_today", return_value="2026-12-13")
        today.start()
        self.addCleanup(today.stop)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("""CREATE TABLE leads(id INTEGER PRIMARY KEY, campaign_id TEXT,
                       received_on TEXT, source TEXT, status TEXT, permission TEXT, followup TEXT)""")
        db.executemany("INSERT INTO leads VALUES (?,?,?,?,?,'allowed','2026-12-13')", [
            (1, "demo-meta", "2026-12-12", "meta", "enrolled"),
            (2, "demo-meta", "2026-12-12", "meta", "qualified"),
            (3, "demo-meta", "2026-12-12", "manual", "qualified"),
            (4, None, "2026-12-12", "meta", "new"),
            (5, "more", "2026-12-11", "meta", "new"),
            (6, "more", "2026-12-14", "meta", "new"),
        ])
        db.execute("UPDATE leads SET permission='opted_out' WHERE id=5")
        ads.init(db)
        mocked = patch.object(ads.ledger, "snapshot", return_value=[
            {"lead_id": 1, "student_id": 1, "paid_paise": 500_000},
            {"lead_id": 1, "student_id": 1, "paid_paise": 125},
            {"lead_id": 3, "student_id": 2, "paid_paise": 1_000_000},
            {"lead_id": 4, "student_id": 3, "paid_paise": 1_000_000},
        ])
        mocked.start()
        self.addCleanup(mocked.stop)

    def spend(self, **kwargs):
        return ads.post(self.db, dict({"action": "spend", "campaign_id": "demo-meta",
                                      "day": "2026-12-12", "amount": "184.50"}, **kwargs))

    def test_linked_outcomes(self):
        report, other = ads.snapshot(self.db)
        self.assertEqual(report["lead_count"], 2)
        self.assertEqual(report["qualified_count"], 2)
        self.assertEqual(report["enrollment_count"], 2)
        self.assertEqual(report["student_count"], 1)
        self.assertEqual(report["verified_fee_paise"], 500_125)
        self.assertEqual(report["cost_per_lead_paise"], 9_225)
        self.assertEqual(report["cost_per_qualified_paise"], 9_225)
        self.assertEqual(report["cost_per_student_paise"], 18_450)
        self.assertIsNone(other["spend_paise"])
        self.assertIsNone(other["cost_per_lead_paise"])
        rendered = ads.render(self.db)
        self.assertIn("₹15.50 under baseline", rendered)
        self.assertIn("₹5,001.25", rendered)
        self.assertIn("Campaign follow-ups due: 1", rendered)
        self.assertIn('method="post" action="/ads"', rendered)

    def test_missing_zero_and_aggregate(self):
        self.spend(campaign_id="more", day="2026-12-11", amount="0")
        report = ads.snapshot(self.db)[1]
        self.assertEqual(report["cost_per_lead_paise"], 0)
        self.assertIsNone(report["cost_per_student_paise"])
        self.spend(campaign_id="no-leads", amount="20.02")
        self.assertIn("₹204.52 reported · ₹4.52 over baseline", ads.render(self.db))

    def test_replay_and_explicit_correction(self):
        self.spend()
        with self.assertRaises(ValueError):
            self.spend(amount="200")
        self.spend(amount="200", original_paise="18450")
        self.spend(amount="200", original_paise="18450")
        with self.assertRaises(ValueError):
            self.spend(amount="199", original_paise="18450")
        ads.init(self.db)
        self.assertEqual(self.db.execute("SELECT count(*) FROM ad_spend").fetchone()[0], 1)
        self.assertEqual(ads.snapshot(self.db)[0]["spend_paise"], 20_000)

    def test_input_validation(self):
        for key, values in {"amount": ["", "-1", "1e2", "2.001", "10000000", "nan", "1,000"],
                            "campaign_id": ["", "<svg>", "\x00", "1.23E10", "a" * 61],
                            "day": ["2026-11-31", "20261212", "3000-01-01"],
                            "action": ["publish", "activate", "delete"]}.items():
            for value in values:
                with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                    self.spend(**{key: value})
        self.assertEqual(ads.snapshot(self.db)[0]["spend_paise"], 18_450)

    def test_escaped_draft_independent_of_spend(self):
        draft = {"action": "draft", "campaign_id": "demo-meta", "name": '"><img src=x>',
                 "notes": "</textarea><script>bad</script>", "budget": "1.2", "channel": "inbox"}
        ads.post(self.db, draft)
        ads.init(self.db)
        text = ads.render(self.db)
        self.assertNotIn("<img", text)
        self.assertNotIn("<script", text)
        self.assertIn("&lt;script&gt;", text)
        self.assertIn("₹1.20/day", text)
        self.assertIn("₹15.50 under baseline", text)
        with self.assertRaises(ValueError):
            ads.post(self.db, {**draft, "channel": "send"})


if __name__ == "__main__":
    unittest.main()
