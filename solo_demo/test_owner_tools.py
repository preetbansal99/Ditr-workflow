"""Synthetic, offline boundary and restore tests for the owner lookup tools."""
import json
import sqlite3
import unittest

if __package__:
    from . import ads, drafts, leads, ledger, owner_tools as tools, verify_backup
else:
    import ads, drafts, leads, ledger, owner_tools as tools, verify_backup


class OwnerTools(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA foreign_keys=ON")
        for module in (leads, ledger, ads, drafts, tools):
            module.init(self.db)
        self.db.commit()

    def rpc(self, method, params=None):
        return tools.dispatch(self.db, {"jsonrpc": "2.0", "id": "demo", "method": method,
                                        "params": {} if params is None else params})

    def call(self, name, **args):
        result = self.rpc("tools/call", {"name": name, "arguments": args})["result"]
        self.assertFalse(result["isError"])
        return result["structuredContent"]

    def test_read_only_discovery_tool_and_form(self):
        changes = self.db.total_changes
        self.db.execute("PRAGMA query_only=ON")
        discovery = self.rpc("server/discover")["result"]
        self.assertIn("2026-07-28", discovery["supportedVersions"])
        available = self.rpc("tools/list")["result"]["tools"]
        self.assertEqual({t["name"] for t in available},
                         {"enrollment_balance", "course_counts", "expense_summary", "followups_due", "meta_day"})
        for spec in available:
            self.assertTrue(spec["annotations"]["readOnlyHint"])
            self.assertFalse(spec["inputSchema"]["additionalProperties"])
        balance = self.call("enrollment_balance", enrollment_id=1)
        self.assertEqual(balance, {"enrollment_id": 1, "source": "/ledger#enrollment-1", "currency": "INR",
                                   "fee_paise": 1_200_000, "paid_paise": 0, "due_paise": 1_200_000, "credit_paise": 0})
        text = tools.post(self.db, {"tool": "enrollment_balance", "enrollment_id": "1"})
        self.assertIn("₹12,000 due", text)
        self.assertIn("/ledger#enrollment-1", text)
        self.assertNotIn("Learner", text)
        self.assertEqual(self.call("expense_summary")["total_paise"], 0)
        self.assertEqual(self.db.total_changes, changes)

    def test_reject_unsupported_malformed_and_excessive_arguments(self):
        before = self.db.total_changes
        self.assertEqual(tools.dispatch(self.db, [])["error"]["code"], -32600)
        self.assertEqual(self.rpc("other")["error"]["code"], -32601)
        self.assertEqual(self.rpc("tools/list", [])["error"]["code"], -32602)
        for value in (True, False, 1.0, "1", [], {"$ne": None}, -1, None, 0, 2**64):
            with self.subTest(value=value):
                params = {"name": "enrollment_balance", "arguments": {"enrollment_id": value}}
                self.assertEqual(self.rpc("tools/call", params)["error"]["code"], -32602)
        for name, arguments in (("enrollment_balance", {}), ("course_counts", {"sql": "ignored"}),
                                ("course_counts", {"course": " "}), ("followups_due", {"as_of":"2026-02-29"}),
                                ("meta_day", {"day":"tomorrow"}), ("post_payment", {}), ("export_snapshot", {})):
            self.assertIn("error", self.rpc("tools/call", {"name": name, "arguments": arguments}))
        missing = self.rpc("tools/call", {"name": "enrollment_balance", "arguments": {"enrollment_id": 999}})
        self.assertTrue(missing["result"]["isError"])
        self.assertNotIn("structuredContent", missing["result"])
        self.assertEqual(self.db.total_changes, before)

    def test_count_seats_not_people_and_filter_contacts(self):
        ledger.post(self.db, {"action":"enroll", "student_id":"1", "course":"Course B", "fee":"5000"})
        counts = self.call("course_counts")
        self.assertEqual((counts["student_count"], counts["enrollment_count"], counts["course_count"]), (1, 2, 2))
        self.assertEqual(self.call("course_counts", course="Course A")["enrollment_count"], 1)
        self.assertEqual(self.call("course_counts", course="' OR 1=1 --")["student_count"], 0)
        self.db.execute("UPDATE leads SET followup='2026-12-12'")
        follow = self.call("followups_due", as_of="2026-12-12")
        self.assertEqual((follow["due_count"], follow["overdue_count"]), (1, 0))
        self.assertEqual(self.call("followups_due", as_of="2026-12-13")["overdue_count"], 1)
        self.db.execute("UPDATE leads SET permission='opted_out' WHERE id=2")
        self.assertEqual(self.call("followups_due", as_of="2026-12-13")["due_count"], 0)

    def test_missing_report_is_not_zero(self):
        self.assertIsNone(self.call("meta_day", day="2025-01-01")["reported_spend_paise"])
        ads.post(self.db, {"action":"spend", "day":"2025-01-01", "campaign_id":"demo-a", "amount":"0"})
        self.assertEqual(self.call("meta_day", day="2025-01-01")["reported_spend_paise"], 0)

    def test_posting_and_isolated_backup_rehearsal(self):
        ledger.post(self.db, dict(action="receipt", enrollment_id="1", amount="5000", reference="0050",
                                  account="Main", paid_at="2025-05-02T10:00"))
        self.assertEqual(self.call("enrollment_balance", enrollment_id=1)["paid_paise"], 0)
        ledger.post(self.db, dict(action="verify", receipt_id="1", bank_amount="5000", bank_reference="0050",
                                  bank_account="Main", bank_at="2025-05-02T10:01", confirmed="yes"))
        ledger.post(self.db, dict(action="expense", amount="1000", payee="Vendor", category="Rent",
                                  reference="EXP0001", account="Main", paid_on="2025-05-02"))
        self.assertEqual(self.call("meta_day", day="2026-12-12")["verified_fee_paise"], 500_000)
        self.assertEqual(self.call("expense_summary")["total_paise"], 100_000)
        # Never export unlisted columns, raw binary, sessions or temporary drafts.
        self.db.execute("ALTER TABLE leads ADD COLUMN future_photo BLOB")
        self.db.execute("UPDATE leads SET future_photo=x'010203'")
        self.db.execute("CREATE TABLE private_sessions (secret TEXT)")
        self.db.execute("INSERT INTO private_sessions VALUES ('private-test')")
        self.db.execute("INSERT INTO lead_preview VALUES(1,'demo','test','private-test')")
        self.db.execute("UPDATE reply_drafts SET body='private-test'")
        changed = self.db.total_changes
        serialized = json.dumps(tools.export_snapshot(self.db))
        for word in ("private-test", "private_sessions", "reply_drafts", "lead_preview", "future_photo"):
            self.assertNotIn(word, serialized)
        snapshot = json.loads(serialized)
        self.assertEqual(snapshot["tables"]["receipts"][0]["reference"], "0050")
        self.assertEqual(verify_backup.verify(snapshot), {
            "enrollments": 1, "paid_paise": 500_000, "due_paise": 700_000,
            "credit_paise": 0, "expenses_paise": 100_000})
        self.assertEqual(self.db.total_changes, changed)
        self.assertTrue(self.db.in_transaction)
        snapshot["tables"]["receipts"][0]["amount_paise"] = 1
        with self.assertRaises(ValueError):
            verify_backup.verify(snapshot)
        snapshot["tables"]["receipts"][0]["extra"] = "no"
        snapshot["tables_sha256"] = tools.digest(snapshot["tables"])
        with self.assertRaises(ValueError):
            verify_backup.verify(snapshot)
        self.db.rollback()
        self.assertEqual(ledger.balance(self.db, 1)["paid_paise"], 0)


if __name__ == "__main__":
    unittest.main()
