"""Offline WhatsApp rehearsal. No caller-supplied account, database or message."""
from __future__ import annotations

import argparse
from contextlib import closing, contextmanager
import hmac
import json
from pathlib import Path
import sqlite3
import sys
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "api"))
import whatsapp as wa


NOW = 1_800_000_000
ACCOUNT = {"waba_id": "101", "phone_number_id": "202"}
PERSON = "IN.00000000000000000000"  # Synthetic, non-dialable fixture.
SIGNING_FIXTURE = "offline-test-only"
REPLY = "Which weekend would suit you?"


def _require(ok, reason):
    if not ok:  # Do not disable checks when Python runs with -O.
        raise RuntimeError(reason)


@contextmanager
def _blocked(reason):
    try:
        yield
    except ValueError as exc:
        if reason not in str(exc):
            raise
    else:
        raise RuntimeError(f"Expected rejection: {reason}")


def _signed_event(ref, *, text=None, status=None, at=NOW, number_id="202"):
    item = {"id": "wamid." + ref, "timestamp": str(at)}
    value = {"messaging_product": "whatsapp", "metadata": {"phone_number_id": number_id}}
    if text is not None:
        value["messages"] = [dict(item, from_user_id=PERSON, type="text", text={"body": text})]
    else:
        value["statuses"] = [dict(item, status=status, recipient_user_id=PERSON)]
    event = {"object": "whatsapp_business_account",
             "entry": [{"id": ACCOUNT["waba_id"], "changes": [{"field": "messages", "value": value}]}]}
    raw = json.dumps(event, ensure_ascii=False).encode()
    return raw, "sha256=" + hmac.new(SIGNING_FIXTURE.encode(), raw, "sha256").hexdigest()


def _ingest(db, raw, signature):
    with db:
        return wa.ingest_webhook(db, raw, signature, app_secret=SIGNING_FIXTURE, **ACCOUNT)


def _once(db, ref, **fields):
    event = _signed_event(ref, **fields)
    _require(_ingest(db, *event) == 1, "New event missing")
    _require(_ingest(db, *event) == 0, "Webhook replay counted twice")


def _dashboard_review():
    # The dashboard's approve_simulated action only accepts its own fictional contacts.
    with closing(sqlite3.connect(":memory:")) as db, db:
        db.execute("PRAGMA foreign_keys=ON")
        wa.init(db, demo=True)
        mid = next(m["id"] for m in wa.view(db)["messages"] if m["can_reply"])
        draft = {"action": "draft", "message_id": mid, "text": REPLY}
        review = {"action": "approve_simulated", "message_id": mid,
                  "draft_id": wa.mutate(db, draft)["draft_id"]}
        result = wa.mutate(db, review)
        _require(result["status"] == "simulated" and wa.mutate(db, review) == result,
                 "Dashboard review was not idempotent")
        return result["status"]


def rehearse():
    """Run as a standalone command, not in the dashboard server process."""
    query = {"hub.mode": "subscribe", "hub.verify_token": "offline", "hub.challenge": "0042"}
    _require(wa.verify_challenge(query, verify_token="offline") == "0042", "GET challenge changed")
    with _blocked("verification"):
        wa.verify_challenge(query, verify_token="wrong")

    # Patch the adapter, not the real clock or HTTP module. Even an accidental
    # call into its normal HTTP implementation has no HTTPS client available.
    with (closing(sqlite3.connect(":memory:")) as db,
          patch.object(wa, "time", SimpleNamespace(time=lambda: NOW)),
          patch.object(wa, "http", SimpleNamespace()),
          patch.object(wa, "_post_text", return_value=("accepted", "wamid.mock-out")) as mock_post):
        db.execute("PRAGMA foreign_keys=ON")
        wa.init(db)
        raw, sig = _signed_event("incoming", text="Any weekend classes?")
        with _blocked("signature"):
            _ingest(db, raw + b" ", sig)
        with _blocked("destination"):
            _ingest(db, *_signed_event("wrong", text="Wrong inbox", number_id="203"))
        _require(not wa.view(db)["messages"], "Invalid webhook wrote data")

        _once(db, "incoming", text="Any weekend classes?", at=NOW-10)
        first, = wa.view(db)["messages"]
        draft = {"action": "draft", "message_id": first["id"], "text": REPLY}
        with _blocked("Permission"), db:
            wa.mutate(db, draft)
        # Synthetic permission evidence for this fixture only. No live grant path.
        with db:
            db.execute("""UPDATE wa_contacts SET permission='allowed'
                WHERE recipient=? AND permission='unknown'""", (PERSON,))
            draft_id = wa.mutate(db, draft)["draft_id"]
        with _blocked("fictional"), db:
            wa.mutate(db, {"action": "approve_simulated", "message_id": first["id"],
                           "draft_id": draft_id})

        # The mock is already installed. No provider token or real recipient.
        config = wa.CloudAPI(**ACCOUNT, token="fixture", version="v0.0", enabled=True)
        review = dict(message_id=first["id"], draft_id=draft_id, reviewed_recipient=PERSON,
                      reviewed_text=REPLY, owner_approved=True)
        with _blocked("approval changed"):
            wa.send_reviewed(db, config, **(review | {"reviewed_text": "Changed after review"}))
        mock_post.assert_not_called()
        _require(wa.send_reviewed(db, config, **review) == "accepted", "Mock review failed")
        with _blocked("approval changed"):
            wa.send_reviewed(db, config, **review)
        _once(db, "mock-out", status="delivered")
        _once(db, "mock-out", status="sent", at=NOW-1)
        reply, = [m for m in wa.view(db)["messages"] if m["direction"] == "outbound"]
        _require(reply["status"] == "delivered", "Late sent event replaced delivery")

        _once(db, "next", text="Can I visit?", at=NOW-3)
        with db:
            next_id, = [m["id"] for m in wa.view(db)["messages"] if m["can_reply"]]
            pending = wa.mutate(db, draft | {"message_id": next_id})["draft_id"]
        _once(db, "stop", text="STOP", at=NOW-2)
        _once(db, "later", text="Hello again", at=NOW-1)
        with _blocked("Draft changed"):
            wa.send_reviewed(db, config, **(review | {"message_id": next_id, "draft_id": pending}))
        messages = wa.view(db)["messages"]
        _require(all(m["permission"] == "opted_out" and not m["can_reply"] for m in messages),
                 "Opt-out did not persist across later messages")
        dashboard = _dashboard_review()
        mock_post.assert_called_once_with(config, PERSON, REPLY)
        return {"mode": "offline", "webhook": "verified", "duplicate_events_added": 0,
                "dashboard_review": dashboard, "mock_attempts": mock_post.call_count,
                "mock_receipt": reply["status"], "after_stop": "blocked", "live_sends": 0}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help="Print machine-readable results")
    args = parser.parse_args()
    report = rehearse()
    if args.json:
        print(json.dumps(report, sort_keys=True))
    else:
        print("PASS · Offline WhatsApp rehearsal. No messages sent.")
        print("Signed inbox verified. Replays ignored. Unverified contacts blocked.")
        print("Dashboard approval simulated. One mock delivery. STOP cancelled the pending reply.")
