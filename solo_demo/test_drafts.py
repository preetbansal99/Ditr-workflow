import re
import sqlite3
import unittest
from html import unescape

import drafts


class DraftTests(unittest.TestCase):
    def setUp(self):
        db = self.db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("CREATE TABLE leads(id INTEGER PRIMARY KEY, name, course, status, permission)")
        db.executemany("INSERT INTO leads VALUES (?, ?, ?, ?, ?)", [
            (1, "<Name>", "Course A", "qualified", "allowed"),
            (2, "Unknown", "Course A", "new", "unknown"),
            (3, "Opted out", "Course A", "new", "opted_out"),
            (4, "Closed", "Course A", "closed", "allowed"),
            (5, "Other", "Course B", "new", "allowed"),
            (6, "Already enrolled", "Course A", "enrolled", "allowed"),
        ])
        drafts.init(db)
        db.commit()

    def prepare(self, lead="", topic="fees", language="en"):
        return drafts.post(self.db, dict(action="prepare", lead_id=lead, topic=topic, language=language))

    def field(self, field):
        match = re.search(f'<textarea id="{field}"[^>]*>(.*?)</textarea>', drafts.render(self.db), re.S)
        self.assertIsNotNone(match)
        return unescape(match.group(1))

    def test_templates_do_not_depend_on_ai_or_leads(self):
        self.db.execute("DELETE FROM leads")
        self.assertNotIn("reply-body", drafts.render(self.db))
        for topic, spec in drafts.TOPICS.items():
            for lang in drafts.LANGUAGES:
                self.prepare(topic=topic, language=lang)
                self.assertEqual(self.field("reply-body"), getattr(spec, lang))
                self.assertIn(spec.facts, self.field("draft-brief"))
                self.assertIn(drafts.SOURCE, self.field("draft-brief"))

    def test_private_text_never_enters_brief_or_markup(self):
        self.prepare()
        generic = self.field("draft-brief")
        self.prepare("1")
        body = "Private edit\n</textarea><script>alert(1)</script>"
        drafts.post(self.db, {"action": "save", "version": "2", "body": body, "lead_id": "3"})
        drafts.init(self.db)
        self.assertEqual(self.field("reply-body"), body)
        self.assertEqual(self.field("draft-brief"), generic)
        self.assertNotIn("<Name>", generic)
        self.assertNotIn("<script>", drafts.render(self.db))
        self.assertIn("&lt;Name&gt;", drafts.render(self.db))
        self.assertEqual(self.db.execute("SELECT lead_id FROM reply_drafts").fetchone()[0], 1)
        self.assertEqual(self.db.execute("SELECT status FROM leads WHERE id=1").fetchone()[0], "qualified")

    def test_blocked_and_unlisted_inputs_cannot_prepare(self):
        for lead in ("2", "3", "4", "5", "6", "7", "1 OR 1=1", "-1"):
            with self.assertRaises(ValueError):
                self.prepare(lead)
        with self.assertRaises(ValueError):
            self.prepare(topic="raw-chat")
        with self.assertRaises(ValueError):
            self.prepare(language="unsanitised")
        with self.assertRaises(ValueError):
            drafts.post(self.db, {"action": "send"})
        self.assertNotIn("reply-body", drafts.render(self.db))

    def test_suppression_blocks_existing_reply_but_not_clear(self):
        self.prepare("1", topic="followup")
        self.db.execute("UPDATE leads SET permission='opted_out' WHERE id=1")
        page = drafts.render(self.db)
        self.assertIn("Draft withheld", page)
        self.assertNotIn("reply-body", page)
        self.assertNotIn("draft-brief", page)
        with self.assertRaises(ValueError):
            drafts.post(self.db, {"action": "save", "version": "1", "body": "Edit"})
        drafts.post(self.db, {"action": "clear", "version": "1"})
        self.assertIsNone(self.db.execute("SELECT body FROM reply_drafts").fetchone()[0])

    def test_stale_or_invalid_writes_leave_saved_work_unchanged(self):
        self.prepare()
        for body in ("  ", "a" * 1201, "a\0b"):
            with self.assertRaises(ValueError):
                drafts.post(self.db, {"action": "save", "version": "1", "body": body})
        drafts.post(self.db, {"action": "save", "version": "1", "body": "An edited draft"})
        for action in ("prepare", "save", "clear"):
            with self.assertRaises(ValueError):
                drafts.post(self.db, {"action": action, "version": "1", "topic": "fees",
                                      "language": "en", "body": "Stale edit"})
        self.assertEqual(self.field("reply-body"), "An edited draft")


if __name__ == "__main__":
    unittest.main()
