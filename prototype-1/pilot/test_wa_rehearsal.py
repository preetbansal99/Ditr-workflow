"""Offline-only checks for the pre-number runbook and command."""
from contextlib import closing
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import call, patch

import wa_rehearsal as demo


class WhatsAppRehearsal(unittest.TestCase):
    def test_repeated_runs_are_independent_and_offline(self):
        original_transport = demo.wa._post_text
        with (patch.object(sqlite3, "connect", wraps=sqlite3.connect) as connect,
              patch("socket.socket", side_effect=AssertionError("Network not allowed")) as socket):
            result = demo.rehearse()
            self.assertEqual(demo.rehearse(), result)
            self.assertEqual(connect.call_args_list, [call(":memory:")] * 4)
            socket.assert_not_called()
        self.assertIs(demo.wa._post_text, original_transport)
        self.assertEqual(result, dict(mode="offline", webhook="verified", duplicate_events_added=0,
                                     dashboard_review="simulated", mock_attempts=1,
                                     mock_receipt="delivered", after_stop="blocked", live_sends=0))

    def test_replay_detected_even_if_metadata_changed(self):
        with closing(sqlite3.connect(":memory:")) as db:
            demo.wa.init(db)
            demo._once(db, "initial", text="Question", at=demo.NOW-5)
            demo._once(db, "stop", text="STOP", at=demo.NOW-3)
            replay = demo._signed_event("initial", text="Different text", at=demo.NOW)
            self.assertEqual(demo._ingest(db, *replay), 0)
            rows = demo.wa.view(db)["messages"]
            self.assertEqual([m["text"] for m in rows], ["Question", "STOP"])
            self.assertTrue(all(m["permission"] == "opted_out" for m in rows))

    def test_regression_fails_run_and_restores_transport(self):
        original_transport = demo.wa._post_text
        ingest = demo.wa.ingest_webhook

        def count_replays(*args, **kwargs):
            return ingest(*args, **kwargs) or 1

        with patch.object(demo.wa, "ingest_webhook", side_effect=count_replays):
            with self.assertRaisesRegex(RuntimeError, "replay"):
                demo.rehearse()
        self.assertIs(demo.wa._post_text, original_transport)

    def test_command_is_portable_and_rejects_database_or_live_flags(self):
        with tempfile.TemporaryDirectory() as directory:
            command = [sys.executable, "-OB", str(Path(demo.__file__).resolve())]
            result = subprocess.run(command + ["--json"], cwd=directory, check=True,
                                    capture_output=True, text=True)
            self.assertEqual(json.loads(result.stdout), demo.rehearse())
            for invalid in (["--db", "other.sqlite"], ["--live"]):
                result = subprocess.run(command + invalid, cwd=directory, capture_output=True)
                self.assertEqual(result.returncode, 2)
            self.assertEqual(list(Path(directory).iterdir()), [])


if __name__ == "__main__":
    unittest.main()
