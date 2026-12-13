"""Synthetic-only inbox tests. HTTPS is replaced before every test."""
from dataclasses import replace
import hmac
import json
from pathlib import Path
import sqlite3
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "api"))
import whatsapp as wa


NOW = 1_800_000_000
BUSINESS = {"waba_id": "101", "phone_number_id": "202"}
USER = "IN.00000000000000000000"
SECRET = "signing-fixture-only"


def incoming(ref="in", body="Any weekend classes?", at=NOW-1, **extra):
    return {"from_user_id": USER, "id": "wamid." + ref, "timestamp": str(at),
            "type": "text", "text": {"body": body}, **extra}


def envelope(*messages, statuses=None, number="202"):
    value = {"messaging_product": "whatsapp", "metadata": {"phone_number_id": number},
             "messages": messages, "statuses": statuses or []}
    return {"object": "whatsapp_business_account",
            "entry": [{"id": "101", "changes": [{"field": "messages", "value": value}]}]}


class WhatsAppTest(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.db.execute("PRAGMA foreign_keys=ON")
        self.clock = self.enterContext(patch.object(wa.time, "time", return_value=NOW))
        self.https = self.enterContext(patch.object(wa.http.client, "HTTPSConnection"))
        self.response = self.https.return_value.getresponse.return_value
        self.response.status = 200
        self.response.read.return_value = b'{"messages":[{"id":"wamid.out"}]}'
        wa.init(self.db)

    def post(self, action, message_id=1, **kwargs):
        with self.db:
            return wa.mutate(self.db, dict(action=action, message_id=message_id, **kwargs))

    def event(self, data):
        body = json.dumps(data, ensure_ascii=False).encode()
        signature = "sha256=" + hmac.new(SECRET.encode(), body, "sha256").hexdigest()
        with self.db:
            return wa.ingest_webhook(self.db, body, signature, app_secret=SECRET, **BUSINESS)

    def test_explicit_demo_seed_only_and_repeat_safe(self):
        self.assertEqual(wa.view(self.db)["messages"], [])
        wa.init(self.db, demo=True)
        data = wa.view(self.db)
        self.assertEqual(data["mode"], "simulation")
        self.assertEqual([m["can_reply"] for m in data["messages"]], [True, True, False])
        self.clock.return_value += 5
        wa.init(self.db, demo=True)
        self.assertEqual(wa.view(self.db), data)

    def test_review_is_single_use_bound_to_text_and_person(self):
        wa.init(self.db, demo=True)
        d1 = self.post("draft", text="First")["draft_id"]
        self.assertEqual(self.post("draft", text="First")["draft_id"], d1)
        d2 = self.post("draft", text="Edited")["draft_id"]
        for message, draft in ((1, d1), (2, d2), (d2, d2)):
            with self.assertRaises(ValueError):
                self.post("approve_simulated", message, draft_id=draft)
        reviewed = self.post("approve_simulated", draft_id=d2)
        self.assertEqual(reviewed, self.post("approve_simulated", draft_id=d2))
        self.assertEqual([r["text"] for r in reviewed["messages"] if r["status"] == "simulated"],
                         ["Edited"])
        with self.assertRaises(ValueError):
            self.post("draft", text="Second send")
        self.https.assert_not_called()

    def test_invalid_actions_are_not_send_paths(self):
        wa.init(self.db, demo=True)
        for body in ("", "  ", "x"*4097, "x\x00", "\ud800", True, 12, []):
            with self.assertRaises(ValueError):
                self.post("draft", text=body)
        for msg in (True, 1.0, 2**63, "1", -1, None):
            with self.assertRaises(ValueError):
                self.post("draft", msg, text="x")
        for action in ("send", "approve", "allow", "bulk", [], "approve_simulated"):
            with self.assertRaises(ValueError):
                self.post(action, text="x", recipient="overridden")
        self.https.assert_not_called()

    def test_window_checked_again_at_approval(self):
        wa.init(self.db, demo=True)
        self.clock.return_value += wa.WINDOW - 1501
        draft = self.post("draft", text="Valid one second before expiry")["draft_id"]
        self.clock.return_value += 1
        with self.assertRaisesRegex(ValueError, "24-hour"):
            self.post("approve_simulated", draft_id=draft)
        self.assertFalse(wa.view(self.db)["messages"][0]["can_reply"])

    def test_manual_suppression_persists_and_voids_draft(self):
        wa.init(self.db, demo=True)
        draft = self.post("draft", text="Will check")["draft_id"]
        self.post("opt_out")
        wa.init(self.db, demo=True)
        with self.assertRaises(ValueError):
            self.post("approve_simulated", draft_id=draft)
        with self.assertRaisesRegex(ValueError, "opted out"):
            self.post("draft", text="Oops")

    def test_handshake_and_raw_signature(self):
        q = {"hub.mode": "subscribe", "hub.verify_token": "match", "hub.challenge": "002"}
        self.assertEqual(wa.verify_challenge(q, verify_token="match"), "002")
        for token in ("", "wrong"):
            with self.assertRaises(ValueError):
                wa.verify_challenge(q, verify_token=token)
        body = json.dumps(envelope(incoming())).encode()
        signature = "sha256=" + hmac.new(SECRET.encode(), body, "sha256").hexdigest()
        for raw, sig in ((body+b" ", signature), (body, ""), (body, "sha1=invalid")):
            with self.assertRaisesRegex(ValueError, "signature"):
                wa.ingest_webhook(self.db, raw, sig, app_secret=SECRET, **BUSINESS)
        self.assertEqual(wa.view(self.db)["messages"], [])

    def test_rejects_mixed_account_batches_before_writing(self):
        for bad in (envelope(incoming(), number="203"), envelope({"id": "missing"})):
            data = envelope(incoming())
            data["entry"].extend(bad["entry"])
            with self.assertRaises(ValueError):
                self.event(data)
        self.assertEqual(wa.view(self.db)["messages"], [])

    def test_verified_duplicate_and_unknown_consent(self):
        data = envelope(incoming("group", group_id="ignore"), incoming())
        self.assertEqual(self.event(data), 1)
        self.assertEqual(self.event(data), 0)
        self.assertEqual(wa.view(self.db)["messages"][0]["permission"], "unknown")
        with self.assertRaisesRegex(ValueError, "Permission"):
            self.post("draft", text="Wait")

    def _staged(self):
        self.event(envelope(incoming()))
        # Explicitly inject a verified fictitious identity, not a live opt-in.
        self.db.execute("UPDATE wa_contacts SET permission='allowed'")
        draft = self.post("draft", text="Review")["draft_id"]
        return dict(message_id=1, draft_id=draft, reviewed_recipient=USER,
                    reviewed_text="Review", owner_approved=True)

    def test_only_latest_message_and_sticky_opt_out(self):
        draft = self._staged()
        self.event(envelope(incoming("late", at=NOW-50)))
        self.assertEqual(self.post("draft", text="Review")["draft_id"], draft["draft_id"])
        self.event(envelope(incoming("new", at=NOW)))
        with self.assertRaisesRegex(ValueError, "latest"):
            self.post("draft", text="Outdated")
        self.event(envelope(incoming("suppression", body="STOP", at=NOW-60), incoming("again")))
        self.assertTrue(all(m["permission"] == "opted_out" and not m["can_reply"]
                            for m in wa.view(self.db)["messages"]))

    def test_only_exact_review_with_separate_config(self):
        staged = self._staged()
        config = wa.CloudAPI(**BUSINESS, version="v27.0", token="fake-test-token")
        self.assertNotIn(config.token, repr(config))
        with self.assertRaises(ValueError):
            wa.send_reviewed(self.db, config, **staged)
        with self.assertRaises(ValueError):
            self.post("approve_simulated", draft_id=staged["draft_id"])
        mocked = replace(config, enabled=True)
        for overrides in [{"owner_approved": False}, {"reviewed_text": "Edited"},
                          {"reviewed_recipient": "IN.123"}]:
            with self.assertRaises(ValueError):
                wa.send_reviewed(self.db, mocked, **(staged | overrides))
        self.https.assert_not_called()

    def test_mocked_post_once_and_status_does_not_regress(self):
        staged = self._staged()
        mocked = wa.CloudAPI(**BUSINESS, version="v27.0", token="fake", enabled=True)
        self.assertEqual(wa.send_reviewed(self.db, mocked, **staged), "accepted")
        with self.assertRaises(ValueError):
            wa.send_reviewed(self.db, mocked, **staged)
        self.https.assert_called_once_with("graph.facebook.com", timeout=10)
        method, path, body, headers = self.https.return_value.request.call_args.args
        self.assertEqual((method, path), ("POST", "/v27.0/202/messages"))
        self.assertEqual(headers["Authorization"], "Bearer fake")
        self.assertEqual(json.loads(body)["recipient"], USER)
        self.assertEqual(json.loads(body)["text"]["body"], "Review")
        for status in ("delivered", "read", "sent"):
            event = envelope(statuses=[dict(id="wamid.out", timestamp=str(NOW), status=status)])
            self.assertEqual(self.event(event), 1)
            self.assertEqual(self.event(event), 0)
        self.assertEqual(wa.view(self.db)["messages"][-1]["status"], "read")

    def test_timeout_is_ambiguous_not_a_retry(self):
        staged = self._staged()
        mocked = wa.CloudAPI(**BUSINESS, version="v27.0", token="fake", enabled=True)
        self.https.return_value.request.side_effect = TimeoutError
        self.assertEqual(wa.send_reviewed(self.db, mocked, **staged), "unknown")
        with self.assertRaises(ValueError):
            wa.send_reviewed(self.db, mocked, **staged)
        self.https.return_value.request.assert_called_once()


if __name__ == "__main__":
    unittest.main()
