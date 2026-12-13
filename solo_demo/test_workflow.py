"""Exercise the real CLI and HTTP workflow on disposable, fictional records."""
import json
import os
import re
import secrets
import subprocess
import sys
import tempfile
import unittest
from http.client import HTTPConnection
from pathlib import Path
from urllib.parse import urlencode


HERE = Path(__file__).resolve().parent
FORM = "application/x-www-form-urlencoded"
PAGES = ("/", "/leads", "/ledger", "/drafts", "/ads", "/scan", "/tools")


class Workflow(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = str(Path(tmp.name) / "demo.sqlite")
        self.password = secrets.token_urlsafe(20)
        self.start()

    def start(self):
        server = subprocess.Popen(
            [sys.executable, str(HERE / "app.py"), "--port", "0", "--db", self.db],
            stdout=subprocess.PIPE, text=True, cwd=HERE,
            env={**os.environ, "DITR_DEMO_PASSWORD": self.password},
        )
        self.addCleanup(self.stop, server)
        self.server = server
        address = re.search(r"http://127\.0\.0\.1:(\d+)", server.stdout.readline())
        self.assertIsNotNone(address, "App did not start on loopback")
        self.port = int(address[1])
        self.cookie = ""
        self.request("/login")
        self.request("/login", 303, urlencode({"password": self.password}))
        page = self.request("/tools")
        self.csrf = re.search(r'name="csrf-token" content="([^"]+)"', page)[1]

    @staticmethod
    def stop(server):
        if server.poll() is None:
            server.terminate()
            server.wait(timeout=5)
        server.stdout.close()

    def request(self, path, status=200, body=None, kind=FORM, **headers):
        connection = HTTPConnection("127.0.0.1", self.port, timeout=5)
        try:
            connection.request("GET" if body is None else "POST", path, body,
                               {"Cookie": self.cookie, "Content-Type": kind, **headers})
            response = connection.getresponse()
            content = response.read().decode()
            self.assertEqual(response.status, status, path)
            if response.getheader("Set-Cookie"):
                self.cookie = response.getheader("Set-Cookie").split(";")[0]
            self.assertEqual(response.getheader("Cache-Control"), "no-store")
            return content
        finally:
            connection.close()

    def submit(self, path, action=None, **fields):
        if action:
            fields["action"] = action
        body = urlencode({"csrf": self.csrf, **fields})
        self.request(path, 303, body)
        return self.request(path)

    def snapshot(self):
        content = self.request("/backup")
        self.assertTrue(all(key not in content for key in
                            (self.password, self.csrf, self.cookie.split("=")[1])))
        return json.loads(content)["tables"]

    def rpc(self, method, **params):
        data = {"jsonrpc": "2.0", "id": 1, "method": method, "params": params}
        reply = self.request("/mcp", 200, json.dumps(data), "application/json",
                             **{"X-CSRF-Token": self.csrf})
        return json.loads(reply)

    def tool(self, name, **arguments):
        response = self.rpc("tools/call", name=name, arguments=arguments)
        return response["result"]["structuredContent"]

    def test_owner_boundaries(self):
        for path in PAGES:
            html = self.request(path)
            self.assertIn("<h1", html, path)
            for form in re.findall(r"<form\b.*?</form>", html, re.S | re.I):
                if 'method="post"' in form.lower():
                    self.assertIn('name="csrf"', form, path)
        self.request("/leads", 403, "action=add")
        self.request("/ledger", 403, urlencode({"csrf": self.csrf}), Origin="https://other.invalid")
        self.request("/mcp", 403, "{}", "application/json")
        before = self.snapshot()
        listed = self.rpc("tools/list")["result"]["tools"]
        self.assertEqual({t["name"] for t in listed}, {
            "enrollment_balance", "course_counts", "expense_summary", "followups_due", "meta_day"
        })
        self.assertTrue(all(t["annotations"]["readOnlyHint"] for t in listed))
        rejected = self.rpc("tools/call", name="post_payment", arguments={})
        self.assertTrue("error" in rejected or rejected["result"].get("isError"))
        self.assertEqual(self.snapshot(), before)
        expired = self.cookie
        self.request("/logout", 303, urlencode({"csrf": self.csrf}))
        self.cookie = expired
        for path in PAGES:
            self.request(path, 303)
        self.request("/backup", 401)
        self.request("/mcp", 401, "{}", "application/json")
        self.request("/login", 401, "password=wrong")

    def test_lead_to_verified_fee(self):
        self.submit("/leads", "add", name="Learner 42", course="Course A", permission="allowed",
                    source="meta", received_on="2026-12-12", external_id="X42", campaign_id="demo-meta")
        lead = next(r for r in self.snapshot()["leads"] if r["external_id"] == "X42")
        self.submit("/ledger", "enroll", student_name=lead["name"], course=lead["course"],
                    fee="12000", lead_id=lead["id"])
        tables = self.snapshot()
        enrollment = next(r for r in tables["enrollments"] if r["lead_id"] == lead["id"])
        eid = enrollment["id"]
        self.assertEqual(next(r for r in tables["leads"] if r["id"] == lead["id"])["status"],
                         "enrolled")

        def check(paid):
            result = self.tool("enrollment_balance", enrollment_id=eid)
            self.assertEqual(result["fee_paise"], 1_200_000)
            self.assertEqual(result["paid_paise"], paid)
            self.assertEqual(result["due_paise"], 1_200_000 - paid)
            self.assertEqual(result["credit_paise"], 0)
            self.assertEqual(result["source"], f"/ledger#enrollment-{eid}")

        receipt = dict(enrollment_id=eid, amount="5000", reference="DEMO500042",
                       account="Main", paid_at="2026-12-12T12:00")
        self.submit("/ledger", "receipt", **receipt)
        check(0)
        self.assertNotIn("₹5,000", self.request("/ads"))
        pending = next(r for r in self.snapshot()["receipts"] if r["enrollment_id"] == eid)
        verification = dict(receipt_id=pending["id"], confirmed="yes", bank_account="Main",
                            bank_reference=receipt["reference"], bank_at="2026-12-12T12:01")
        self.submit("/ledger", "verify", bank_amount="4000", **verification)
        check(0)
        self.submit("/ledger", "verify", bank_amount="5000", **verification)
        check(500_000)
        self.assertIn("₹7,000", self.request("/ledger"))
        self.assertIn("₹5,000", self.request("/ads"))
        self.assertIn("₹5,000", self.request("/"))
        lookup = self.submit("/tools", tool="enrollment_balance", enrollment_id=eid)
        self.assertIn("₹7,000", lookup)
        self.submit("/ledger", "verify", bank_amount="5000", **verification)
        self.submit("/ledger", "receipt", **receipt)
        check(500_000)
        self.assertEqual(len(self.snapshot()["receipts"]), len(tables["receipts"]) + 1)
        initial = self.tool("expense_summary")["total_paise"]
        self.submit("/ledger", "expense", payee="Demo supplier", category="Printing",
                    amount="1000", paid_on="2026-12-12", account="Main", reference="OUT12345")
        self.assertEqual(self.tool("expense_summary")["total_paise"], initial + 100_000)
        check(500_000)
        self.stop(self.server)
        self.start()
        check(500_000)
        self.assertEqual(self.tool("expense_summary")["total_paise"], initial + 100_000)

    def test_same_student_two_courses_not_two_people(self):
        original = self.tool("course_counts")
        fields = dict(student_id=1, course="Course B", fee="1000", request_id="demo-course-b")
        self.submit("/ledger", "enroll", **fields)
        self.submit("/ledger", "enroll", **fields)
        after = self.tool("course_counts")
        self.assertEqual(after["enrollment_count"], original["enrollment_count"] + 1)
        self.assertEqual(after["student_count"], original["student_count"])
        self.assertEqual(self.tool("course_counts", course="Course B")["student_count"], 1)

    def test_preview_import_and_suppression(self):
        csv = ("source,external_id,name,course,permission,received_on,campaign_id\n"
               "meta,X48,Learner 48,Course A,allowed,2026-12-12,demo-meta")
        before = self.snapshot()["leads"]
        page = self.submit("/leads", "preview", csv=csv)
        self.assertEqual(self.snapshot()["leads"], before)
        batch = re.search(r'name="batch_id" value="([^"]+)"', page)[1]
        self.submit("/leads", "confirm", batch_id=batch)
        self.submit("/leads", "confirm", batch_id=batch)
        leads = self.snapshot()["leads"]
        self.assertEqual(len(leads), len(before) + 1)
        lid = next(r for r in leads if r["external_id"] == "X48")["id"]
        due = self.tool("followups_due", as_of="2026-12-13")["due_count"]
        self.submit("/leads", "update", id=lid, status="qualified", followup="2026-12-12")
        self.assertEqual(self.tool("followups_due", as_of="2026-12-13")["due_count"], due + 1)
        draft = dict(topic="fees", language="en", lead_id=lid)
        html = self.submit("/drafts", "prepare", **draft)
        self.assertIn('id="reply-body"', html)
        self.assertNotIn("reply_drafts", self.snapshot())
        self.submit("/leads", "optout", id=lid)
        self.assertEqual(self.tool("followups_due", as_of="2026-12-13")["due_count"], due)
        self.assertNotIn('id="reply-body"', self.request("/drafts"))
        self.assertNotIn('id="reply-body"', self.submit("/drafts", "prepare", **draft))
        row = next(r for r in self.snapshot()["leads"] if r["id"] == lid)
        self.assertEqual(row["permission"], "opted_out")

    def test_spend_correction_not_new_spend(self):
        def spend():
            return next(r["spend_paise"] for r in self.snapshot()["ad_spend"]
                        if r["campaign_id"] == "demo-meta" and r["day"] == "2026-12-12")
        key = dict(campaign_id="demo-meta", day="2026-12-12")
        self.assertEqual(spend(), 18_450)
        self.assertIsNone(self.tool("meta_day", day="2026-12-10")["reported_spend_paise"])
        self.submit("/ads", "draft", campaign_id="draft-only", name="Course A",
                    channel="form", budget="200")
        self.assertTrue(any(r["campaign_id"] == "draft-only" for r in self.snapshot()["ad_drafts"]))
        self.submit("/ads", "spend", amount="184.50", **key)
        self.submit("/ads", "spend", amount="192", **key)
        self.assertEqual(spend(), 18_450)
        self.submit("/ads", "spend", amount="192", original_paise=18450, **key)
        self.assertEqual(spend(), 19_200)
        self.submit("/ads", "spend", amount="187", original_paise=18450, **key)
        self.assertEqual(spend(), 19_200)
        self.assertEqual(self.tool("meta_day", day=key["day"])["reported_spend_paise"], 19_200)
        self.assertEqual(self.tool("expense_summary")["total_paise"], 0)

    def test_invalid_image_never_posts(self):
        before = self.snapshot()
        body = ('--demo\r\nContent-Disposition: form-data; name="csrf"\r\n\r\n'
                + self.csrf + '\r\n--demo\r\nContent-Disposition: form-data; name="image"; '
                'filename="sample.png"\r\nContent-Type: image/png\r\n\r\nnot png\r\n--demo--\r\n')
        self.request("/scan", 400, body, "multipart/form-data; boundary=demo")
        self.assertEqual(self.snapshot(), before)


if __name__ == "__main__":
    unittest.main(verbosity=2)
