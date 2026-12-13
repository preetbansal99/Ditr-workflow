"""Exercise the real Prototype 1 CLI through HTTP, with disposable records only."""
import json
import os
import re
import secrets
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from contextlib import closing
from datetime import datetime, timedelta, timezone
from http.client import HTTPConnection
from pathlib import Path
from urllib.parse import urlencode, urljoin

ROOT = Path(__file__).resolve().parents[1]
TABS = ("overview", "activity", "leads", "calendar", "fees", "ads", "settings")
JSON_PATHS = ("/api/inbox", "/mcp", "/api/action/leads", "/api/action/fees",
              "/api/action/ads", "/api/action/drafts")
IST = timezone(timedelta(hours=5, minutes=30))


class Integration(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = Path(tmp.name) / "test.sqlite"
        self.password = secrets.token_urlsafe(24)
        self.today = datetime.now(IST).date().isoformat()
        self.start()

    def start(self, **options):
        # Don't inherit deployment credentials, proxy settings or an owner DB.
        env = {k: os.environ[k] for k in ("PATH", "SYSTEMROOT", "LANG") if k in os.environ}
        proc = subprocess.Popen(
            [sys.executable, "-B", str(ROOT / "api/server.py"), "--port", "0",
             "--db", str(self.db), f"--demo-password={self.password}"],
            cwd=self.db.parent, stdout=subprocess.PIPE, text=True, env={**env, **options},
        )
        self.addCleanup(self.stop, proc)
        self.proc = proc
        match = re.search(r"http://127\.0\.0\.1:(\d+)", proc.stdout.readline())
        self.assertIsNotNone(match, "Prototype 1 did not start on loopback")
        self.port = int(match[1])
        self.cookie = self.csrf = ""
        self.headers = {}

    @staticmethod
    def stop(proc):
        if proc.poll() is None:
            proc.terminate()
            proc.wait(timeout=5)
        proc.stdout.close()

    def request(self, path, status=200, body=None, **headers):
        mime = "application/x-www-form-urlencoded"
        if isinstance(body, (dict, list)):
            mime = "application/json"
            body = json.dumps(body)
        with closing(HTTPConnection("127.0.0.1", self.port, timeout=8)) as conn:
            conn.request("POST" if body is not None else "GET", path, body,
                         {"Content-Type": mime, "Cookie": self.cookie, **self.headers, **headers})
            resp = conn.getresponse()
            content = resp.read().decode()
        self.assertEqual(resp.status, status, path)
        self.assertEqual(resp.getheader("Cache-Control"), "no-store", path)
        self.last = resp.headers
        if resp.getheader("Set-Cookie"):
            self.cookie = resp.getheader("Set-Cookie").split(";")[0]
        if resp.headers.get_content_type() == "application/json" and content:
            return json.loads(content)
        return content

    def login(self):
        self.request("/login", 303, urlencode({"password": self.password}))
        self.assertIn("HttpOnly", self.last["Set-Cookie"])
        self.assertIn("SameSite=Strict", self.last["Set-Cookie"])
        self.assertEqual("Secure" in self.last["Set-Cookie"], bool(self.headers.get("X-DITR-Origin")))
        self.csrf = self.request("/api/session")["csrf"]
        self.assertTrue(self.csrf)

    def form(self, path, action, **fields):
        self.request(path, 303, urlencode({"action": action, "csrf": self.csrf, **fields}))

    def post(self, path, data, status=200, **headers):
        return self.request(path, status, data, **{"X-CSRF-Token": self.csrf, **headers})

    def action(self, tab, action, **fields):
        payload = {"action": action, **{k: str(v) for k, v in fields.items()}}
        self.assertTrue(self.post("/api/action/" + tab, payload)["message"])

    def tables(self):
        backup = self.request("/backup")
        for private in (self.cookie.partition("=")[2], self.password, self.csrf):
            self.assertNotIn(private, json.dumps(backup))
        return backup["tables"]

    def rpc(self, method, **params):
        body = {"jsonrpc": "2.0", "id": 17, "method": method, "params": params}
        reply = self.post("/mcp", body)
        self.assertEqual(reply["id"], 17)
        return reply

    def tool(self, name, **args):
        return self.rpc("tools/call", name=name, arguments=args)["result"]["structuredContent"]

    def test_session_and_cross_origin_boundaries(self):
        self.request("/", 303)
        self.assertEqual(self.last["Location"], "/login")
        self.request("/login", 401, "password=incorrect")
        for path in ("/api/session", "/api/inbox", "/backup", *("/api/view/" + k for k in TABS)):
            self.request(path, 401)
        for path in JSON_PATHS:
            self.request(path, 401, {})
        self.login()
        before = self.request("/api/inbox")
        for path in JSON_PATHS:
            self.request(path, 403, {})
            self.post(path, {}, 403, **{"X-CSRF-Token": "invalid"})
            self.post(path, {}, 403, Origin="https://other.invalid")
            self.post(path, {}, 403, **{"Sec-Fetch-Site": "cross-site"})
            self.post(path, "{", 400, **{"Content-Type": "application/json"})
        self.request("/leads", 403, "action=add")
        self.assertEqual(before, self.request("/api/inbox"))
        old = self.cookie
        self.form("/logout", "")
        self.cookie = old
        self.request("/api/session", 401)
        self.post("/mcp", {}, 401)

    def test_shell_styles_and_local_module_dependencies_are_served(self):
        self.login()
        shell = self.request("/")
        assets = set(re.findall(r"""(?:href|src)=["'](/assets/[^"']+\.(?:css|js))["']""", shell))
        self.assertIn("/assets/main.js", assets)
        self.assertIn("/assets/shell.css", assets)
        seen = set()
        while assets:
            path = assets.pop()
            seen.add(path)
            source = self.request(path)
            self.assertTrue(source.strip(), path)
            if path.endswith(".css"):
                self.assertEqual(self.last.get_content_type(), "text/css", path)
                continue
            self.assertIn(self.last.get_content_type(), ("text/javascript", "application/javascript"), path)
            # Static imports and import('./file.js') within the flat asset directory.
            imports = re.findall(r"""(?:from\s*|import\s*\(?\s*)["'](\./[^"']+\.js)["']""", source)
            assets.update({urljoin(path, dep) for dep in imports} - seen)
        self.assertIn("/assets/inbox.js", seen)

    def test_dashboard_and_views_do_not_mask_missing_data(self):
        self.login()
        self.assertIn("DITR", self.request("/"))
        for path in ("/leads", "/ledger", "/ads", "/scan", "/tools", "/drafts"):
            self.assertIn('name="csrf"', self.request(path))
        for tab in TABS:
            view = self.request("/api/view/" + tab)
            for key in ("title", "subtitle"):
                self.assertTrue(view[key], tab)
            for key in ("stats", "columns", "rows"):
                self.assertIsInstance(view[key], list, tab)
        self.request("/api/view/not-a-tab", 404)
        # Break only this disposable fixture. No mock lead list should replace it.
        with closing(sqlite3.connect(self.db)) as db, db:
            db.execute("ALTER TABLE leads RENAME TO unavailable_leads")
        failed = self.request("/api/view/leads", 500)
        self.assertIn("error", failed)
        self.assertNotIn("rows", failed)
        self.assertNotIn("unavailable_leads", str(failed))

    def test_csv_preview_dedupe_schedule_and_optout(self):
        self.login()
        label = "QA import"
        row = f"meta,QA-CSV,{label},Course Q,allowed,{self.today},qa-campaign"
        csv = "source,external_id,name,course,permission,received_on,campaign_id\n" + row + "\n" + row
        before = self.tables()["leads"]
        self.form("/leads", "preview", csv=csv)
        self.assertEqual(self.tables()["leads"], before)
        token = re.search(r'name="batch_id" value="([^"]+)"', self.request("/leads"))[1]
        self.assertNotIn(token, str(self.request("/api/view/leads")))
        for _ in range(2):
            self.form("/leads", "confirm", batch_id=token)
        leads = self.tables()["leads"]
        self.assertEqual(len(leads), len(before) + 1)
        lid = next(r["id"] for r in leads if r["external_id"] == "QA-CSV")
        self.assertIn(label, [r["name"] for r in self.request("/api/view/leads")["rows"]])
        previous = self.tool("followups_due", as_of=self.today)["due_count"]
        self.action("leads", "update", id=lid, status="qualified", followup=self.today)
        self.assertEqual(self.tool("followups_due", as_of=self.today)["due_count"], previous + 1)
        self.assertIn(lid, [r["id"] for r in self.request("/api/view/calendar")["rows"]])
        self.action("leads", "optout", id=lid)
        self.assertNotIn(lid, [r["id"] for r in self.request("/api/view/calendar")["rows"]])
        self.assertEqual(self.tool("followups_due", as_of=self.today)["due_count"], previous)

    def test_lead_receipt_ads_and_expenses_survive_restart(self):
        self.login()
        # Deliberately distinct from the fixture's campaign and reporting day.
        day, campaign = "2025-01-08", "qa-ad"
        self.action("ads", "draft", campaign_id=campaign, name="QA campaign", channel="form", budget="200")
        self.action("leads", "add", name="QA learner", course="Course Q", source="meta",
                  external_id="QA-1", campaign_id=campaign, permission="allowed", received_on=day)
        lead = next(r for r in self.tables()["leads"] if r["external_id"] == "QA-1")
        cohort = self.tool("meta_day", day=day)
        self.assertEqual(cohort["lead_count"], 1)
        self.assertIsNone(cohort["reported_spend_paise"])
        self.form("/ads", "spend", campaign_id=campaign, day=day, amount="183.70")
        self.assertEqual(self.tool("meta_day", day=day)["reported_spend_paise"], 18_370)
        report = next(r for r in self.request("/api/view/ads")["rows"] if r["campaign"] == campaign)
        self.assertEqual((report["spend"], report["leads"]), ("₹183.70", 1))
        self.assertEqual(self.tool("expense_summary")["total_paise"], 0)
        self.action("fees", "enroll", lead_id=lead["id"], course=lead["course"], fee="12000")
        tables = self.tables()
        eid = next(r["id"] for r in tables["enrollments"] if r["lead_id"] == lead["id"])
        self.assertEqual(next(r for r in tables["leads"] if r["id"] == lead["id"])["status"], "enrolled")
        reference = "QA-ACCT-123"
        receipt = dict(enrollment_id=eid, amount="5000.25", reference=reference,
                       account="Main", paid_at=day + "T12:00")
        self.form("/ledger", "receipt", **receipt)
        rid = next(r["id"] for r in self.tables()["receipts"] if r["enrollment_id"] == eid)
        verify = dict(receipt_id=rid, bank_account="Main", bank_reference=reference,
                      bank_at=day + "T12:01", confirmed="yes")
        self.form("/ledger", "verify", **verify, bank_amount="5000")
        self.assertEqual(self.tool("enrollment_balance", enrollment_id=eid)["paid_paise"], 0)
        self.assertEqual(self.tool("meta_day", day=day)["verified_fee_paise"], 0)
        pending = self.request("/api/view/fees")
        self.assertNotIn(reference, str(pending))
        self.assertEqual(next(r["status"] for r in pending["receipts"] if r["id"] == rid), "Pending")
        self.assertEqual(pending["totals"]["pending_paise"], 500_025)
        for _ in range(2):
            self.form("/ledger", "verify", **verify, bank_amount="5000.25")
        self.form("/ledger", "receipt", **{**receipt, "reference": "qaacct123"})
        self.action("fees", "expense", amount="150.50", paid_on=day, account="Main",
                  reference="QA-OUT", category="Printing", payee="QA supplies")
        self.assertEqual(len(self.tables()["receipts"]), len(tables["receipts"]) + 1)
        summary = self.request("/api/view/overview")["primary"]
        self.assertEqual((summary["verified_paise"], summary["outgoing_paise"]), (500_025, 15_050))
        fees = self.request("/api/view/fees")
        record = next(r for r in fees["rows"] if r["id"] == eid)
        self.assertEqual((record["due"], record["pending"]), ("₹6,999.75", "₹0"))
        self.assertIn("QA supplies", [r["payee"] for r in fees["expenses"]])
        self.assertTrue(any(r["kind"] == "Receipt" and r["status"] == "Verified"
                            for r in self.request("/api/view/activity")["rows"]))
        saved = self.tables()
        old_cookie = self.cookie
        self.stop(self.proc)
        self.assertTrue(self.db.is_file())
        self.start()
        self.request("/api/session", 401, Cookie=old_cookie)
        self.login()
        self.assertEqual(self.tables(), saved)
        self.assertEqual(self.tool("enrollment_balance", enrollment_id=eid)["due_paise"], 699_975)
        self.assertEqual(self.tool("meta_day", day=day)["verified_fee_paise"], 500_025)
        self.assertEqual(self.tool("expense_summary")["total_paise"], 15_050)

    def test_bad_dashboard_actions_never_commit(self):
        self.login()
        before = self.tables()
        self.post("/api/action/fees", {"action": "expense", "amount": 500}, 400)
        self.post("/api/action/ads", {"action": "publish", "campaign_id": "qa-draft"}, 400)
        self.post("/api/action/leads", {"action": "add", "name": "", "course": "Invalid"}, 400)
        self.post("/api/action/fees", {"action": "receipt", "amount": "0.001", "enrollment_id": "1"}, 400)
        self.assertEqual(self.tables(), before)

    def test_mcp_read_tools_cannot_write_or_send(self):
        self.login()
        before = self.tables(), self.request("/api/inbox")
        tools = self.rpc("tools/list")["result"]["tools"]
        self.assertEqual({t["name"] for t in tools}, {
            "enrollment_balance", "course_counts", "expense_summary", "followups_due",
            "meta_day", "reply_brief",
        })
        self.assertTrue(all(t["annotations"]["readOnlyHint"] for t in tools))
        self.assertGreater(self.tool("course_counts")["enrollment_count"], 0)
        brief = self.tool("reply_brief", topic="fees", language="en")
        self.assertTrue(brief["review_required"])
        self.assertTrue(brief["template"])
        self.post("/mcp", {"jsonrpc": "2.0", "method": "notifications/initialized"}, 202)
        for name in ("post_payment", "send_whatsapp", "approve_simulated", "publish_ad"):
            result = self.rpc("tools/call", name=name, arguments={})
            self.assertTrue("error" in result or result["result"].get("isError"))
        self.assertEqual((self.tables(), self.request("/api/inbox")), before)

    def test_inbox_requires_review_of_the_current_draft_and_never_sends(self):
        self.login()
        inbox = self.request("/api/inbox")
        self.assertEqual(inbox["mode"], "simulation")
        mid = next(r["id"] for r in inbox["messages"] if r["direction"] == "inbound" and r["can_reply"])
        first = self.post("/api/inbox", dict(action="draft", message_id=mid, text="First draft"))
        revision = self.post("/api/inbox", dict(action="draft", message_id=mid, text="Reviewed reply"))
        self.assertNotEqual(first["draft_id"], revision["draft_id"])
        self.post("/api/inbox", dict(action="approve_simulated", message_id=mid,
                                     draft_id=first["draft_id"]), 400)
        self.post("/api/inbox", dict(action="send", message_id=mid, draft_id=revision["draft_id"]), 400)
        self.assertNotIn("simulated", [r["status"] for r in self.request("/api/inbox")["messages"]])
        approval = dict(action="approve_simulated", message_id=mid, draft_id=revision["draft_id"])
        self.assertEqual(self.post("/api/inbox", approval)["status"], "simulated")
        self.stop(self.proc)
        self.start()
        self.login()
        # A lost response must not create two approvals on retry.
        self.assertEqual(self.post("/api/inbox", approval)["status"], "simulated")
        resumed = self.request("/api/inbox")
        self.assertEqual(resumed["mode"], "simulation")
        sent = [r["text"] for r in resumed["messages"] if r["status"] == "simulated"]
        self.assertEqual(sent, ["Reviewed reply"])

    def linked_contact(self):
        lead = next(r for r in self.tables()["leads"] if r["external_id"] == "M-002")
        inbox = self.request("/api/inbox")["messages"]
        inbound = next(r for r in inbox if r["contact"] == lead["name"] and r["direction"] == "inbound")
        self.assertTrue(inbound["can_reply"])
        return lead["id"], inbound["id"]

    def test_lead_optout_blocks_prepared_reply_in_both_editors(self):
        self.login()
        lid, mid = self.linked_contact()
        self.action("drafts", "prepare", topic="fees", language="en", lead_id=lid)
        self.assertIn('id="reply-body"', self.request("/drafts"))
        reply = self.post("/api/inbox", dict(action="draft", message_id=mid, text="Weekend course"))
        self.action("leads", "optout", id=lid)
        self.assertNotIn('id="reply-body"', self.request("/drafts"))
        self.post("/api/inbox", dict(action="approve_simulated", message_id=mid,
                                     draft_id=reply["draft_id"]), 400)
        self.assertFalse(any(r["can_reply"] for r in self.request("/api/inbox")["messages"]
                             if r["message_id"] == mid))

    def test_inbox_optout_clears_linked_lead_followup(self):
        self.login()
        lid, mid = self.linked_contact()
        self.assertIn(lid, [r["id"] for r in self.request("/api/view/calendar")["rows"]])
        self.post("/api/inbox", dict(action="opt_out", message_id=mid))
        lead = next(r for r in self.tables()["leads"] if r["id"] == lid)
        self.assertEqual((lead["permission"], lead["followup"]), ("opted_out", ""))
        self.assertNotIn(lid, [r["id"] for r in self.request("/api/view/calendar")["rows"]])
        self.post("/api/inbox", dict(action="draft", message_id=mid, text="Blocked"), 400)
        self.post("/api/action/drafts", dict(action="prepare", topic="fees", language="en",
                                             lead_id=str(lid)), 400)

    def test_snapshot_can_be_reopened_as_an_independent_database(self):
        self.login()
        lid, mid = self.linked_contact()
        self.action("leads", "update", id=lid, status="qualified", followup="2027-02-20")
        self.post("/api/inbox", dict(action="draft", message_id=mid, text="Pending review"))
        saved, inbox = self.tables(), self.request("/api/inbox")
        self.assertNotIn("Pending review", str(saved))  # JSON backup is intentionally partial.
        old_cookie, original = self.cookie, self.db
        self.stop(self.proc)
        self.db = original.with_name("restored data.sqlite")
        copy = subprocess.run(
            [sys.executable, "-B", str(ROOT / "hosting/portable_db.py"), "copy",
             str(original), str(self.db)], capture_output=True, text=True, check=True, timeout=10,
        )
        self.assertTrue(json.loads(copy.stdout)["verified"])
        self.start()
        self.request("/api/session", 401, Cookie=old_cookie)
        self.login()
        self.assertEqual(self.tables(), saved)
        self.assertEqual(self.request("/api/inbox"), inbox)
        self.post("/api/inbox", dict(action="opt_out", message_id=mid))
        self.assertNotEqual(self.tables(), saved)
        with closing(sqlite3.connect(original.as_uri() + "?mode=ro", uri=True)) as db:
            self.assertEqual(db.execute("SELECT permission FROM leads WHERE id=?", (lid,)).fetchone()[0],
                             "allowed")

    def test_optional_mcp_service_token_grants_no_dashboard_session(self):
        self.stop(self.proc)
        origin = "https://example.invalid"
        edge, mcp = secrets.token_urlsafe(32), secrets.token_urlsafe(32)
        self.start(DITR_ORIGIN=origin, DITR_EDGE_TOKEN=edge, DITR_MCP_TOKEN=mcp)
        self.headers = {"Authorization": "Bearer " + edge, "X-DITR-Origin": origin}
        call = {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                "params": {"name": "course_counts", "arguments": {}}}
        self.request("/mcp", 403, call)
        self.headers["X-DITR-MCP-Token"] = mcp
        result = self.request("/mcp", 200, call)["result"]
        self.assertGreater(result["structuredContent"]["student_count"], 0)
        self.assertNotIn("Set-Cookie", self.last)
        self.request("/mcp", 403, call, Authorization="Bearer wrong")
        self.request("/mcp", 403, call, Cookie="browser=present")
        self.request("/mcp", 401, call, Origin=origin)
        self.request("/api/inbox", 401)
        self.request("/backup", 401)
        self.request("/api/action/ads", 403, {"action": "draft"})

    def test_proxy_requires_edge_and_owner_credentials(self):
        self.stop(self.proc)
        origin, edge = "https://example.invalid", secrets.token_urlsafe(32)
        self.start(DITR_ORIGIN=origin, DITR_EDGE_TOKEN=edge)
        self.request("/login", 403)
        self.headers = {"Authorization": "Bearer " + edge}
        self.request("/login", 403)
        self.headers.update({"X-DITR-Origin": origin, "Origin": origin})
        self.request("/api/view/fees", 401)
        self.login()
        self.request("/api/view/fees")
        self.assertNotIn(edge, self.request("/"))
        self.post("/mcp", {}, 403, Origin="https://another.invalid")
        self.post("/mcp", {}, 403, Origin="")
        self.request("/api/session", 403, Authorization="Bearer wrong")
        self.form("/logout", "")
        self.request("/api/session", 401)


if __name__ == "__main__":
    unittest.main(verbosity=2)
