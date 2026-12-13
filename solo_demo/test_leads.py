"""Offline tests for the owner-only enquiry workflow."""
import re
import sqlite3
import unittest

import leads


class LeadTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA foreign_keys=ON")
        self.addCleanup(self.db.close)
        with self.db:
            leads.init(self.db)

    def post(self, action, **kwargs):
        with self.db:
            return leads.post(self.db, dict(action=action, **kwargs))

    def get(self, key):
        return self.db.execute("SELECT * FROM leads WHERE id=?", (key,)).fetchone()

    def preview(self, *lines):
        self.post("preview", csv=",".join(leads.FIELDS) + "\n" + "\n".join(lines))
        return re.search(r'name="batch_id" value="([^"]+)"', leads.render(self.db))[1]

    def test_state_and_permission_guards(self):
        self.assertRaises(ValueError, self.post, "update", id="1", status="new")
        self.assertRaises(ValueError, self.post, "update", id="3", followup="2026-12-20")
        self.assertRaises(ValueError, self.post, "permit", id="3")
        self.post("permit", id="3", reviewed="yes")
        self.assertRaises(ValueError, self.post, "update", id="3", followup="2026-12-10")
        self.post("update", id="3", status="qualified", followup="2026-12-20")
        self.assertEqual(self.get(3)["followup"], "2026-12-20")
        self.assertRaises(ValueError, self.post, "update", id="3", status="enrolled")
        self.post("optout", id="3")
        self.assertEqual(self.get(3)["followup"], "")
        self.assertRaises(ValueError, self.post, "permit", id="3", reviewed="yes")
        self.assertRaises(ValueError, self.post, "update", id="3", followup="2026-12-21")
        leads.init(self.db)
        self.assertEqual(self.get(3)["permission"], "opted_out")

    def test_manual_exact_dedupe_and_escape(self):
        row = {"name": "<Demo>", "course": "A & B", "external_id": "00004"}
        self.post("add", **row)
        self.assertRaises(ValueError, self.post, "add", **row)
        self.post("add", source="website", **row)
        self.assertEqual(self.get(4)["external_id"], "00004")
        self.assertEqual(self.get(5)["permission"], "unknown")
        self.assertIn("&lt;Demo&gt; · A &amp; B", leads.render(self.db))
        self.assertNotIn("<Demo>", leads.render(self.db))

    def test_batch_reconciliation_and_replay(self):
        row = "meta,M-8,Learner 08,Course A,allowed,2026-12-12,demo-meta"
        unknown = "unknown,007,Learner 07,Course C,,2026-12-12,"
        other = row.replace("M-8", "M-88")
        token = self.preview(row, row, unknown, other, other.replace("Course A", "Course B"),
                             row.replace("M-8", "2E-08"), row.replace("12-12", "13-12"),
                             row.replace("Learner 08", "=formula()"), "bad")
        self.assertIsNone(self.get(4))
        self.assertNotIn("=formula()", leads.render(self.db))
        result = self.post("confirm", batch_id=token)
        self.assertIn("9 rows: 1 allowed, 1 blocked, 0 opt-out updates, 1 duplicates, 2 conflicts, 4 invalid.", result)
        self.assertRaises(ValueError, self.post, "confirm", batch_id=token)
        self.assertEqual(self.get(5)["permission"], "unknown")
        self.assertEqual(self.db.execute("SELECT count(*) FROM lead_preview").fetchone()[0], 0)
        self.assertNotIn("Learner", self.db.execute("SELECT receipt FROM lead_imports").fetchone()[0])
        self.post("confirm", batch_id=self.preview(row, unknown))
        self.assertIsNone(self.get(6))

    def test_batch_optout_wins_and_cannot_be_reverted(self):
        orig = "meta,M-002,Learner 02,Course A,allowed,2026-12-12,demo-meta"
        token = self.preview(orig, orig.replace("allowed", "opted_out"))
        self.assertEqual(self.get(2)["permission"], "allowed")
        self.assertIn("1 opt-out updates", self.post("confirm", batch_id=token))
        self.post("confirm", batch_id=self.preview(orig))
        self.assertEqual(self.get(2)["status"], "qualified")
        self.assertEqual(self.get(2)["permission"], "opted_out")
        self.assertEqual(self.get(2)["followup"], "")

    def test_stale_or_discarded_preview_and_atomic_failure(self):
        row = "manual,FOUR,Learner 04,Course A,allowed,2026-12-12,"
        old = self.preview(row)
        latest = self.preview(row, row.replace("FOUR", "FIVE"))
        self.assertRaises(ValueError, self.post, "confirm", batch_id=old)
        self.db.execute("""CREATE TRIGGER simulated_failure BEFORE INSERT ON leads
                         WHEN NEW.external_id='FIVE' BEGIN SELECT RAISE(ABORT,'test'); END""")
        self.assertRaises(sqlite3.IntegrityError, self.post, "confirm", batch_id=latest)
        self.assertIsNone(self.get(4))
        self.post("add", external_id="FOUR", name="Learner 04", course="Course A")
        self.assertRaises(ValueError, self.post, "confirm", batch_id=latest)
        self.post("discard", batch_id=latest)
        self.assertRaises(ValueError, self.post, "confirm", batch_id=latest)
        self.assertIsNone(self.get(5))


if __name__ == "__main__":
    unittest.main()
