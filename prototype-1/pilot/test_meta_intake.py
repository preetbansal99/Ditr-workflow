"""Offline checks including the real local preview, confirm and suppression paths."""
import csv
import io
import os
import sqlite3
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1]))
from solo_demo import leads
from meta_intake import IntakeError, MAX_BYTES, convert, main

EXAMPLE = HERE / "examples/meta-synthetic.csv"
SAMPLE = EXAMPLE.read_bytes()
CONFIG = {"form_id": "501", "course": "Course A"}
MAPPED = dict(CONFIG, consent_column="ditr_whatsapp_consent", allow_value="YES", opt_out_value="NO")


def rows(text):
    return list(csv.DictReader(io.StringIO(text)))


class MetaIntake(unittest.TestCase):
    def test_safe_default_roundtrip_and_time_zone(self):
        preview = convert(SAMPLE, **CONFIG)
        self.assertEqual(preview.splitlines()[0], ",".join(leads.FIELDS))
        records = rows(preview)
        self.assertEqual(len(records), 3)
        self.assertEqual(records[0]["external_id"], "l:00071")
        self.assertEqual({r["campaign_id"] for r in records}, {"c:8001"})
        self.assertEqual({r["received_on"] for r in records}, {"2026-12-11"})
        self.assertEqual({r["permission"] for r in records}, {"unknown"})
        for record in records:
            self.assertEqual(leads._clean(record), record)
        self.assertNotIn("Sample A", preview)
        self.assertNotIn("example.invalid", preview)

    def test_aliases_and_encoding_keep_stable_ids(self):
        source = SAMPLE.decode().replace("id,", "lead_id,", 1).replace("l:", "").replace(
            "cmp:", "").replace("f:501", "501").replace(",", "\t")
        for encoding in ("utf-8-sig", "utf-16"):
            self.assertEqual(convert(source.encode(encoding), **CONFIG), convert(SAMPLE, **CONFIG))

    def test_exact_reviewed_mapping_only(self):
        converted = rows(convert(SAMPLE, **MAPPED))
        self.assertEqual([r["permission"] for r in converted], ["allowed", "unknown", "opted_out"])
        for override in ({"consent_column": "phone_number"}, {"consent_column": "whatsapp_permission"},
                         {"allow_value": None}, {"opt_out_value": None}, {"allow_value": "NO"},
                         {"opt_out_value": "YES"}, {"allow_value": "yes"}):
            with self.assertRaises(IntakeError):
                convert(SAMPLE, **{**MAPPED, **override})
        for value in (b"YES ", b"Yes", b"maybe", b"=yes()", b"08933443322"):
            with self.assertRaises(IntakeError) as err:
                convert(SAMPLE.replace(b",YES", b"," + value), **MAPPED)
            self.assertNotIn(value.decode(), str(err.exception))

    def test_ambiguous_columns_records_and_counts_fail_closed(self):
        first, row, *_ = SAMPLE.splitlines()
        for bad in (b"", b"\x00", b"\x8f", first, SAMPLE + b'\n"unfinished', SAMPLE + b"\nbad,row",
                    SAMPLE.replace(b"id,", b"lead_id,id,", 1),
                    SAMPLE.replace(b"ad_name", b"ID "), SAMPLE.replace(b"form_id", b"missing"),
                    SAMPLE.replace(b"f:501", b"f:500", 1), SAMPLE.replace(b"l:00071", b"1.2E+15"),
                    SAMPLE.replace(b"cmp:8001", b"+8001"), SAMPLE.replace(b"cmp:8001", b""),
                    SAMPLE.replace(b"+0000", b""), SAMPLE.replace(b"+0000", b"+0060"),
                    SAMPLE.replace(b"2026-12-10", b"2026-02-30"), SAMPLE.replace(b"2026", b"9999"),
                    SAMPLE + b"\n" + row.replace(b"8001", b"8002"),
                    b"x" * (MAX_BYTES + 1), first + b"\n" + (row + b"\n") * 101):
            with self.assertRaises(IntakeError):
                convert(bad, **CONFIG)
        self.assertEqual(len(rows(convert(first + b"\n" + (row + b"\n") * 100, **CONFIG))), 100)

    def test_formula_and_private_contact_fields_are_never_copied(self):
        malicious = SAMPLE.replace(b"Sample A", b'"=CMD(), tampered\nsample"').replace(
            b"@example.invalid,", b"@example.invalid,+910000000000")
        self.assertEqual(convert(malicious, **MAPPED), convert(SAMPLE, **MAPPED))
        for course in ("=formula()", "@name", "Course 123456789", "Course A\nextra", "Course a@x.test"):
            with self.assertRaises(IntakeError):
                convert(SAMPLE, form_id="501", course=course)

    def test_cli_no_overwrite_no_partial_bad_batch_no_echo(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "new.csv"
            source = Path(tmp) / "sample.csv"
            source.write_bytes(SAMPLE + b"\nnot-an-id,private@invalid")
            args = [str(source), "--form-id", "501", "--course", "Course A", "--out", str(target)]
            out, err = io.StringIO(), io.StringIO()
            with redirect_stdout(out), redirect_stderr(err):
                self.assertEqual(main(args), 2)
                self.assertFalse(target.exists())
                source.write_bytes(SAMPLE)
                self.assertEqual(main(args), 0)
                self.assertEqual(main(args), 2)
            self.assertFalse(out.getvalue())
            self.assertNotIn("private", err.getvalue())
            self.assertNotIn(str(source), err.getvalue())
            self.assertEqual(target.read_text(), convert(SAMPLE, **CONFIG))
            if os.name == "posix":
                self.assertEqual(target.stat().st_mode & 0o077, 0)

    def test_staged_review_replay_and_withdrawal(self):
        db = sqlite3.connect(":memory:")
        db.row_factory = sqlite3.Row
        self.addCleanup(db.close)
        leads.init(db)

        def preview(source):
            result = leads.post(db, {"action": "preview", "csv": convert(source, **MAPPED)})
            batch = db.execute("SELECT batch_id FROM lead_preview").fetchone()[0]
            return result, batch

        def confirm(token):
            return leads.post(db, {"action": "confirm", "batch_id": token})

        def state():
            return list(map(tuple, db.execute(
                "SELECT permission, followup FROM leads WHERE campaign_id='c:8001' ORDER BY external_id")))

        result, token = preview(SAMPLE)
        self.assertIn("1 allowed, 2 blocked", result)
        self.assertEqual(state(), [])
        confirm(token)
        self.assertEqual(state(), [("allowed", ""), ("unknown", ""), ("opted_out", "")])
        self.assertIn("3 duplicates", confirm(preview(SAMPLE)[1]))
        db.execute("UPDATE leads SET followup='2026-12-15' WHERE external_id='l:00071'")
        withdrawn = SAMPLE.splitlines()[1].replace(b",YES", b",NO")
        self.assertIn("1 opt-out updates", confirm(preview(SAMPLE + b"\n" + withdrawn)[1]))
        self.assertIn("1 conflicts", confirm(preview(SAMPLE)[1]))
        self.assertEqual(state()[0], ("opted_out", ""))


if __name__ == "__main__":
    unittest.main()
