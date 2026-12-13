"""Dashboard read-model tests against the same SQLite tables as the owner actions."""
import json
import sqlite3
import sys
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent))
sys.path.insert(0, str(ROOT / "api"))

import views
from solo_demo import ads, leads, ledger

TODAY = "2026-12-13"
TABS = ("overview", "activity", "leads", "calendar", "fees", "ads", "settings")


class DashboardViews(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA foreign_keys = ON")
        for module, attr, value in ((views, "_today", TODAY), (ads, "_today", TODAY),
                                    (ledger, "_now", datetime(2026, 12, 13, 19, 30))):
            clock = patch.object(module, attr, return_value=value)
            clock.start()
            self.addCleanup(clock.stop)
        with self.db:
            for module in (leads, ledger, ads):
                module.init(self.db)
            # Never depend on display fixtures in the original demo.
            for table in ("ad_spend", "ad_drafts", "enrollments", "students", "leads"):
                self.db.execute("DELETE FROM " + table)

    def read(self, tab):
        return views.view(self.db, tab)

    def lead(self, key="A", *, permission="allowed", source="meta", campaign="test-meta", day=TODAY):
        leads.post(self.db, dict(action="add", external_id=key, name="Learner " + key,
                                 permission=permission, source=source, campaign_id=campaign,
                                 received_on=day, course="Field studies"))
        return self.db.execute("SELECT max(id) FROM leads").fetchone()[0]

    def enroll(self, lead_id):
        ledger.post(self.db, dict(action="enroll", lead_id=str(lead_id), course="Field studies", fee="1250.75"))

    def receipt(self, ref="TEST001", amount="500.50"):
        ledger.post(self.db, dict(action="receipt", enrollment_id="1", reference=ref,
                                  amount=amount, paid_at=TODAY + "T11:00", account="Main"))

    def verify(self, ref="TEST001", amount="500.50"):
        ledger.post(self.db, dict(action="verify", receipt_id="1", confirmed="yes", bank_amount=amount,
                                  bank_reference=ref, bank_account="Main", bank_at=TODAY + "T11:01"))

    def test_all_tabs_read_only_serializable_empty_state(self):
        before = self.db.total_changes
        self.db.execute("PRAGMA query_only = ON")
        for tab in TABS:
            with self.subTest(tab=tab):
                data = self.read(tab)
                self.assertEqual(TODAY, data["as_of"])
                self.assertTrue(data["title"] and data["subtitle"] and data["columns"])
                self.assertEqual(len(data["stats"]), 4)
                if tab != "settings":
                    self.assertEqual(data["rows"], [])
                self.assertEqual(json.loads(json.dumps(data)), data)
        self.assertEqual(before, self.db.total_changes)
        self.assertFalse(self.db.in_transaction)
        for invalid in ("", "profile", "fees/../ads", "sqlite_master", None, ["overview"]):
            with self.assertRaises(ValueError):
                self.read(invalid)

    def test_calendar_permissions_stages_and_overdue(self):
        for i, (permission, stage, followup) in enumerate((
            ("allowed", "qualified", "2026-12-11"), ("allowed", "new", TODAY),
            ("allowed", "contacted", "2026-12-15"), ("allowed", "new", ""),
            ("unknown", "qualified", TODAY), ("opted_out", "qualified", TODAY),
            ("allowed", "closed", TODAY), ("allowed", "enrolled", TODAY),
        )):
            key = self.lead(str(i), permission=permission, day="2026-12-10")
            # A stale schedule in old data must not resurrect a blocked lead.
            self.db.execute("UPDATE leads SET status=?,followup=? WHERE id=?", (stage, followup, key))
        calendar = self.read("calendar")
        self.assertEqual([r["status"] for r in calendar["rows"]], ["Overdue", "Today", "Upcoming"])
        self.assertEqual([r["value"] for r in calendar["stats"]], [1, 1, 1, 1])
        pipeline = self.read("leads")
        self.assertEqual(sum(bool(r["followup"]) for r in pipeline["rows"]), 3)
        self.assertEqual([r["value"] for r in pipeline["stats"]], [5, 2, 1, 1])
        leads.post(self.db, {"action": "optout", "id": "1"})
        primary = self.read("overview")["primary"]
        self.assertEqual((primary["open_leads"], primary["due_followups"]), (4, 1))
        self.assertEqual([r["id"] for r in self.read("calendar")["rows"]], [2, 3])
        # Reading a dashboard must not commit the caller's transaction.
        self.db.rollback()
        self.assertEqual(self.read("leads")["rows"], [])

    def test_bank_review_and_expenses_never_double_count(self):
        self.enroll(self.lead(day="2026-12-11"))
        self.receipt()
        self.receipt()
        self.receipt("TEST002", "90")
        ledger.post(self.db, {"action": "reject", "receipt_id": "2"})
        self.assertEqual(self.read("fees")["totals"]["pending_count"], 1)
        before = self.read("overview")["primary"]
        self.assertEqual((before["verified"], before["due"], before["pending"]), ("₹0", "₹1,250.75", "₹500.50"))
        self.assertEqual(self.read("ads")["rows"][0]["verified"], "₹0")
        self.verify()
        self.verify()
        ledger.post(self.db, dict(action="expense", reference="OUT001", payee="Supplier",
                                  category="Books", amount="20.75", account="Main", paid_on=TODAY))
        fees = self.read("fees")
        self.assertEqual([r["status"] for r in fees["receipts"]], ["Rejected", "Verified"])
        self.assertEqual(fees["expenses"][0]["amount"], "₹20.75")
        self.assertEqual(fees["rows"][0]["due"], "₹750.25")
        primary = self.read("overview")["primary"]
        self.assertEqual((primary["verified"], primary["pending"], primary["outgoing"]), ("₹500.50", "₹0", "₹20.75"))
        self.assertEqual(primary["due_paise"], 75025)
        cohort = self.read("ads")["rows"][0]
        self.assertEqual((cohort["day"], cohort["verified"]), ("2026-12-11", "₹500.50"))
        for tab in TABS:
            data = self.read(tab)
            for row in data["rows"]:
                for col in data["columns"]:
                    self.assertIsInstance(row[col["key"]], (str, int))
            self.assertNotRegex(json.dumps(data), r"TEST001|TEST002|OUT001|Main")

    def test_one_student_many_courses_and_excess_kept_per_enrollment(self):
        self.enroll(self.lead())
        self.receipt(amount="1500")
        self.verify(amount="1500")
        ledger.post(self.db, dict(action="enroll", lead_id="1", course="Another course", fee="300"))
        primary = self.read("overview")["primary"]
        self.assertEqual((primary["students"], primary["enrollments"]), (1, 2))
        self.assertEqual((primary["credit"], primary["due"]), ("₹249.25", "₹300"))
        self.assertEqual([r["status"] for r in self.read("fees")["rows"]], ["Credit", "Due"])
        self.assertEqual(self.read("ads")["rows"][0]["enrollments"], 2)

    def test_missing_zero_report_and_daily_reference_are_different(self):
        self.lead("A")
        self.lead("B", campaign="")
        self.lead("C", campaign="another-ad")
        primary = self.read("overview")["primary"]
        self.assertIsNone(primary["reported_today_paise"])
        self.assertEqual((primary["reported_today"], primary["baseline"]), ("Not reported", "₹200"))
        self.assertEqual(self.read("ads")["stats"][1]["value"], "Not reported")
        ads.post(self.db, dict(action="spend", campaign_id="test-meta", day=TODAY, amount="0"))
        primary = self.read("overview")["primary"]
        self.assertEqual(primary["reported_today_paise"], 0)
        cohorts = self.read("ads")
        self.assertEqual(cohorts["stats"][2]["value"], 2)
        self.assertIn("1 more", cohorts["stats"][2]["note"])
        by_id = {r["campaign"]: r for r in cohorts["rows"]}
        self.assertEqual((by_id["test-meta"]["spend"], by_id["test-meta"]["cpl"]), ("₹0", "₹0"))
        self.assertEqual((by_id["another-ad"]["spend"], by_id["another-ad"]["cpl"]), ("Not reported", "—"))
        ads.post(self.db, dict(action="spend", campaign_id="another-ad", day=TODAY, amount="250.25"))
        ads.post(self.db, dict(action="spend", campaign_id="only-report", day="2026-12-11", amount="50"))
        self.assertEqual(self.read("ads")["stats"][1]["value"], "₹300.25")
        primary = self.read("overview")["primary"]
        self.assertEqual((primary["reported_today"], primary["baseline"], primary["outgoing"]), ("₹250.25", "₹200", "₹0"))

    def test_trend_is_eight_ist_days_and_activity_masks_private_values(self):
        self.lead("A", day="2026-12-05")
        self.lead("B", day="2026-12-06")
        self.lead("C", source="manual", campaign="")
        self.db.execute("UPDATE leads SET name='Example 98765 43210',external_id='PRIVATE-ID' WHERE id=1")
        self.db.execute("UPDATE lead_events SET kind='import:SECRET-FORM-TOKEN', created_at='2026-12-12 19:01:00'")
        ads.post(self.db, dict(action="draft", campaign_id="demo-only", channel="form",
                               name="user@example.test", notes="PRIVATE-NOTE", budget="400"))
        overview = self.read("overview")
        self.assertEqual(len(overview["trend"]), 8)
        self.assertEqual(overview["trend"][0], {"day": "2026-12-06", "meta": 1, "other": 0})
        self.assertEqual(overview["trend"][-1], {"day": TODAY, "meta": 0, "other": 1})
        event = next(r for r in self.read("activity")["rows"] if r["kind"] == "Lead")
        self.assertEqual((event["when"], event["status"]), ("2026-12-13 00:31", "Imported"))
        for tab in TABS:
            self.assertNotRegex(json.dumps(self.read(tab)), r"98765|PRIVATE-ID|SECRET-FORM-TOKEN|user@|PRIVATE-NOTE")


if __name__ == "__main__":
    unittest.main()
