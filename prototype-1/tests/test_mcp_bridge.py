"""Offline JSON-RPC and process-level tests against disposable synthetic data."""

import io
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest

API = Path(__file__).resolve().parents[1] / "api"
sys.path.insert(0, str(API))
import mcp_bridge as bridge
import ads
import drafts
import leads
import ledger


def rpc(method, **params):
    return {"jsonrpc": "2.0", "id": 7, "method": method, "params": params}


class Bridge(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "sample #1.db"
        self.db = db = sqlite3.connect(self.path)
        self.addCleanup(db.close)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        for module in (leads, ledger, ads, drafts):
            module.init(db)
        db.execute("UPDATE reply_drafts SET body='private body'")
        db.execute("UPDATE enrollments SET student_name='private learner'")
        db.execute("UPDATE leads SET name='private lead'")
        db.commit()

    def call(self, name, **arguments):
        return bridge.dispatch(self.db, rpc("tools/call", name=name, arguments=arguments))

    def test_discovery_and_legacy_handshake(self):
        meta = {"io.modelcontextprotocol/protocolVersion": "2026-07-28",
                "io.modelcontextprotocol/clientInfo": {"name": "test", "version": "1"},
                "io.modelcontextprotocol/clientCapabilities": {}}
        discover = bridge.dispatch(self.db, rpc("server/discover", _meta=meta))["result"]
        self.assertEqual(discover["supportedVersions"], ["2026-07-28"])
        self.assertEqual(discover["capabilities"], {"tools": {}})
        self.assertEqual(discover["resultType"], "complete")
        self.assertEqual(discover["cacheScope"], "private")
        init = rpc("initialize", protocolVersion="2025-11-25", capabilities={},
                   clientInfo={"name": "test", "version": "1.0"})
        self.assertEqual(bridge.dispatch(self.db, init)["result"]["protocolVersion"], "2025-11-25")
        self.assertIsNone(bridge.dispatch(self.db, {"jsonrpc": "2.0", "method": "notifications/initialized"}))
        meta["io.modelcontextprotocol/protocolVersion"] = "2999-01-01"
        rejected = bridge.dispatch(self.db, rpc("tools/list", _meta=meta))
        self.assertEqual(rejected["error"]["code"], -32022)
        self.assertEqual(rejected["error"]["data"]["supported"], ["2026-07-28"])

    def test_all_tools_read_only_and_minimized(self):
        before = self.db.total_changes
        self.db.execute("PRAGMA query_only=ON")
        listed = bridge.dispatch(self.db, rpc("tools/list"))["result"]["tools"]
        samples = {"enrollment_balance": {"enrollment_id": 1}, "course_counts": {},
                   "meta_day": {"day": "2025-05-02"}, "expense_summary": {},
                   "followups_due": {"as_of": "2026-12-13"},
                   "reply_brief": {"topic": "fees", "language": "hinglish"}}
        self.assertEqual({d["name"] for d in listed}, set(samples))
        results = {}
        for spec in listed:
            self.assertTrue(spec["annotations"]["readOnlyHint"])
            self.assertFalse(spec["annotations"]["openWorldHint"])
            self.assertFalse(spec["inputSchema"]["additionalProperties"])
            name = spec["name"]
            response = self.call(name, **samples[name])["result"]
            self.assertFalse(response["isError"])
            self.assertNotIn("private ", json.dumps(response))
            self.assertNotIn("Learner", json.dumps(response))
            results[name] = response["structuredContent"]
        self.assertEqual(results["course_counts"]["student_count"], 1)
        self.assertEqual(results["followups_due"]["due_count"], 1)
        self.assertEqual(results["expense_summary"]["total_paise"], 0)
        self.assertIsNone(results["meta_day"]["reported_spend_paise"])
        self.assertTrue(results["reply_brief"]["review_required"])
        self.assertEqual(results["reply_brief"]["template"], drafts.TOPICS["fees"].hinglish)
        self.assertEqual(self.db.total_changes, before)

    def test_verified_receipts_only(self):
        ledger.post(self.db, dict(action="receipt", enrollment_id="1", amount="5000",
                                  reference="Demo001", account="Main", paid_at="2025-05-02T10:00"))
        def result():
            response = self.call("enrollment_balance", enrollment_id=1)["result"]
            self.assertNotIn("Demo001", json.dumps(response))
            self.assertNotIn("Main", json.dumps(response))
            return response["structuredContent"]
        self.assertEqual(result()["paid_paise"], 0)
        ledger.post(self.db, dict(action="verify", receipt_id="1", bank_amount="5000",
                                  bank_reference="Demo001", bank_account="Main",
                                  bank_at="2025-05-02T10:01", confirmed="yes"))
        self.assertEqual(result()["paid_paise"], 500_000)
        self.assertEqual(result()["due_paise"], 700_000)
        self.assertEqual(result()["source"], "/ledger#enrollment-1")

    def test_refuses_sends_exports_untrusted_inputs_and_database_errors(self):
        before = self.db.total_changes
        for name in ("send_whatsapp", "draft_save", "post_payment", "export_snapshot", "sql"):
            self.assertEqual(self.call(name)["error"]["code"], -32602)
        for name, args in (("reply_brief", {"topic": "fees", "message": "private body"}),
                           ("reply_brief", {"topic": "fees", "lead_id": 2}),
                           ("reply_brief", {"topic": ["fees"]}),
                           ("reply_brief", {"topic": "schedule", "language": "other"}),
                           ("meta_day", {"day": "2030-02-29"}),
                           ("course_counts", {"query": "private body"}),
                           ("enrollment_balance", {"enrollment_id": True}),
                           ("enrollment_balance", {"enrollment_id": 999})):
            response = self.call(name, **args)
            self.assertTrue(response["result"]["isError"])
            self.assertNotIn("structuredContent", response["result"])
            self.assertNotIn("private body", json.dumps(response))
        self.assertEqual(self.db.total_changes, before)
        self.db.close()
        response = self.call("course_counts")
        self.assertEqual(response["error"]["code"], -32603)
        self.assertNotIn("closed database", json.dumps(response))

    def test_malformed_protocol_requests(self):
        for bad in (None, {}, [], {**rpc("ping"), "id": True},
                    {**rpc("ping"), "id": 2**60}, {**rpc("ping"), "method": 1}):
            self.assertEqual(bridge.dispatch(self.db, bad)["error"]["code"], -32600)
        self.assertEqual(bridge.dispatch(self.db, rpc("resources/list"))["error"]["code"], -32601)
        self.assertEqual(bridge.dispatch(self.db, rpc("tools/list", _meta=[]))["error"]["code"], -32602)
        self.assertEqual(bridge.dispatch(self.db, rpc("initialize"))["error"]["code"], -32602)

    def test_stdio_recovers_and_does_not_split_oversized_calls(self):
        line = json.dumps(rpc("ping")).encode() + b"\n"
        sink = io.StringIO()
        bridge.stdio(self.db, io.BytesIO(b"\xff\n" + b" " * (bridge.MAX_LINE + 1) + line + line), sink)
        first, second, third = map(json.loads, sink.getvalue().splitlines())
        self.assertEqual(first["error"]["code"], -32700)
        self.assertEqual(second["error"]["code"], -32600)
        self.assertEqual(third["result"]["resultType"], "complete")

    def test_stdio_process_opens_only_an_existing_database(self):
        cmd = [sys.executable, "-B", str(API / "mcp_bridge.py"), "--db"]
        messages = [rpc("server/discover"), {"jsonrpc": "2.0", "method": "notifications/initialized"},
                    rpc("tools/call", name="enrollment_balance", arguments={"enrollment_id": 1})]
        before = self.path.read_bytes()
        run = subprocess.run(cmd + [str(self.path)], text=True, capture_output=True, check=True,
                             input="".join(json.dumps(r) + "\n" for r in messages), timeout=5)
        self.assertFalse(run.stderr)
        discover, balance = map(json.loads, run.stdout.splitlines())
        self.assertIn("supportedVersions", discover["result"])
        self.assertEqual(balance["result"]["structuredContent"]["due_paise"], 1_200_000)
        self.assertEqual(before, self.path.read_bytes())
        missing = self.path.with_name("absent.sqlite")
        run = subprocess.run(cmd + [str(missing)], text=True, input="", capture_output=True, timeout=5)
        self.assertNotEqual(run.returncode, 0)
        self.assertFalse(missing.exists())
        self.assertNotIn(str(missing), run.stderr)


if __name__ == "__main__":
    unittest.main()
