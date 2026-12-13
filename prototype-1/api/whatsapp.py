"""Owner-reviewed inbox. The prototype HTTP API can only simulate a reply.

The optional Cloud API adapter below is not an HTTP route, an MCP tool, or
a background worker. Database transactions belong to the caller, except for
send_reviewed(), which needs a dedicated connection for its durable claim.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
import hmac
import http.client
import json
import re
import sqlite3
import time


WINDOW = 24 * 60 * 60
LIMIT = 4096
DEMO = "simulation"


def init(db, *, demo=False):
    db.execute("""CREATE TABLE IF NOT EXISTS wa_contacts(
        id INTEGER PRIMARY KEY, scope TEXT NOT NULL, recipient TEXT NOT NULL,
        label TEXT NOT NULL, lead_id INTEGER,
        permission TEXT NOT NULL DEFAULT 'unknown'
          CHECK(permission IN ('unknown','allowed','opted_out')),
        UNIQUE(scope,recipient))""")
    db.execute("""CREATE TABLE IF NOT EXISTS wa_messages(
        id INTEGER PRIMARY KEY, contact_id INTEGER NOT NULL REFERENCES wa_contacts(id),
        reply_to INTEGER REFERENCES wa_messages(id), external_id TEXT UNIQUE,
        at INTEGER NOT NULL, reviewed_at INTEGER, text TEXT NOT NULL,
        status TEXT NOT NULL CHECK(status IN ('received','unsupported','draft',
          'superseded','simulated','dispatching','unknown','accepted','sent',
          'delivered','read','failed')))""")
    db.execute("""CREATE UNIQUE INDEX IF NOT EXISTS wa_once ON wa_messages(reply_to)
        WHERE reply_to IS NOT NULL AND status != 'superseded'""")
    db.execute("""CREATE INDEX IF NOT EXISTS wa_latest
        ON wa_messages(contact_id,at DESC,id DESC) WHERE reply_to IS NULL""")
    db.execute("""CREATE TABLE IF NOT EXISTS wa_receipts(
        scope TEXT NOT NULL, external_id TEXT NOT NULL, status TEXT NOT NULL,
        at INTEGER NOT NULL, PRIMARY KEY(scope,external_id,status))""")
    if demo is True:
        # Stable IDs mean a restart cannot reopen the window or undo an opt-out.
        now = int(time.time())
        lead = None
        if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='leads'").fetchone():
            lead = db.execute("""SELECT id FROM leads WHERE source='meta'
                AND external_id='M-002' AND name='Learner 02'""").fetchone()
        for key, text, offset, link in (
                ("02", "Do you have a weekend batch for Course A?", 1500, lead[0] if lead else None),
                ("04", "Could you share the Course A fee and instalment options?", 800, None),
                ("05", "Please stop messaging me.", 300, None)):
            db.execute("""INSERT OR IGNORE INTO wa_contacts(scope,recipient,label,permission,lead_id)
                VALUES(?,?,?,'allowed',?)""", (DEMO, "demo-"+key, "Learner "+key, link))
            _receive(db, DEMO, "demo-"+key, "demo-in-"+key, now-offset, text)


def _write_lock(db):
    if not db.in_transaction:
        db.execute("BEGIN IMMEDIATE")


def _suppress(db, contact_id):
    db.execute("UPDATE wa_contacts SET permission='opted_out' WHERE id=?", (contact_id,))
    db.execute("""UPDATE wa_messages SET status='superseded'
        WHERE contact_id=? AND status='draft'""", (contact_id,))
    lead_id = db.execute("SELECT lead_id FROM wa_contacts WHERE id=?", (contact_id,)).fetchone()[0]
    if lead_id is not None:
        updated = db.execute("""UPDATE leads SET permission='opted_out',followup=''
            WHERE id=? AND permission!='opted_out'""", (lead_id,))
        if updated.rowcount:
            db.execute("INSERT INTO lead_events(lead_id,kind) VALUES (?,'opted_out')", (lead_id,))


_STOP = re.compile(
    r"\b(?:stop|unsubscribe|opt[ -]?out|remove me|no more messages|"
    r"(?:do not|don['’]?t) (?:contact|message|text)|message mat|msg mat)\b", re.I)


def _receive(db, scope, recipient, external_id, at, text):
    """Record a signed inbound once. Unknown identities get no contact permission."""
    if db.execute("SELECT 1 FROM wa_messages WHERE external_id=?", (external_id,)).fetchone():
        return False
    db.execute("""INSERT OR IGNORE INTO wa_contacts(scope,recipient,label)
        VALUES (?,?,?)""", (scope, recipient, recipient))
    contact = db.execute("SELECT id FROM wa_contacts WHERE scope=? AND recipient=?",
                         (scope, recipient)).fetchone()[0]
    db.execute("""INSERT INTO wa_messages(contact_id,external_id,at,text,status)
        VALUES (?,?,?,?,?)""", (contact, external_id, at, text or "Unsupported message. Review in WhatsApp.",
                                "received" if text else "unsupported"))
    if text and _STOP.search(text):
        _suppress(db, contact)
    else:
        # A late delivery of an older event must not invalidate a newer reply.
        db.execute("""UPDATE wa_messages SET status='superseded'
            WHERE contact_id=? AND status='draft' AND reply_to!=(
              SELECT id FROM wa_messages WHERE contact_id=? AND reply_to IS NULL
              ORDER BY at DESC,id DESC LIMIT 1)""", (contact, contact))
    return True


_SELECT = """SELECT m.*, c.scope,c.recipient,c.label,c.permission,c.lead_id,
    (SELECT id FROM wa_messages WHERE contact_id=m.contact_id
     AND reply_to IS NULL ORDER BY at DESC,id DESC LIMIT 1) AS latest,
    EXISTS(SELECT 1 FROM wa_messages WHERE reply_to=m.id AND status
           NOT IN ('draft','superseded')) AS handled
    FROM wa_messages m JOIN wa_contacts c ON c.id=m.contact_id"""


def _rows(db, clause="", args=()):
    cur = db.cursor()
    cur.row_factory = sqlite3.Row
    return cur.execute(_SELECT + " " + clause, args)


def _permission(db, row):
    if row["lead_id"] is None or row["permission"] == "opted_out":
        return row["permission"]
    lead = db.execute("SELECT permission FROM leads WHERE id=?", (row["lead_id"],)).fetchone()
    if lead and lead[0] == "opted_out":
        return "opted_out"
    return row["permission"] if lead and lead[0] == "allowed" else "unknown"


def _reason(row, permission, now):
    if permission != "allowed":
        return "Contact opted out." if permission == "opted_out" else "Permission not verified."
    if row["id"] != row["latest"]:
        return "Reply to the latest message instead."
    if row["status"] != "received":
        return "Review this message in WhatsApp."
    if row["handled"]:
        return "Reply already reviewed."
    if not 0 <= now - row["at"] < WINDOW:
        return "Outside the 24-hour reply window. Templates are disabled."
    return ""


def view(db):
    """Private, chronological owner view. No tokens or provider metadata."""
    now, messages, reasons = int(time.time()), [], {}
    for row in _rows(db, "ORDER BY m.at,m.id"):
        inbound = row["reply_to"] is None
        permission = _permission(db, row)
        if inbound:
            reasons[row["id"]] = _reason(row, permission, now)
        parent = row["reply_to"] or row["id"]
        reason = reasons.get(parent, "Reload this conversation.")
        if not inbound and row["status"] != "draft":
            reason = "Draft replaced." if row["status"] == "superseded" else "Reply already reviewed."
        messages.append(dict(id=row["id"], text=row["text"], status=row["status"],
                             at=datetime.fromtimestamp(row["at"], timezone.utc).isoformat(),
                             direction="inbound" if inbound else "outbound", message_id=parent,
                             contact=row["label"], permission=permission, reason=reason,
                             can_reply=not reason))
    return {"mode": DEMO, "messages": messages}


def _id(value):
    if type(value) is not int or not 0 < value < 2**53:
        raise ValueError("Select a valid message.")
    return value


def _inbound(db, message_id):
    row = _rows(db, "WHERE m.id=? AND m.reply_to IS NULL", (_id(message_id),)).fetchone()
    if not row:
        raise ValueError("Inbound message not found.")
    return row


def _draft(db, message_id, draft_id):
    draft = _rows(db, "WHERE m.id=? AND m.reply_to=?", (_id(draft_id), message_id)).fetchone()
    if not draft or draft["status"] == "superseded":
        raise ValueError("Draft changed. Review the current text before approving.")
    return draft


def _text(value):
    if (not isinstance(value, str) or not 1 <= len(value.strip()) <= LIMIT or
            re.search(r"[\x00-\x08\x0b-\x1f\x7f\ud800-\udfff]", value)):
        raise ValueError("Enter 1–4096 characters without control characters.")
    return value.strip()


def mutate(db, payload):
    """Only the authenticated, CSRF-protected dashboard invokes this method."""
    action = payload.get("action") if isinstance(payload, dict) else None
    fields = {"draft": {"text"}, "approve_simulated": {"draft_id"}, "opt_out": set()}
    if not isinstance(action, str) or action not in fields or set(payload) != (
            {"action", "message_id"} | fields[action]):
        raise ValueError("Choose one inbox action with the required fields.")
    _write_lock(db)
    msg = _inbound(db, payload["message_id"])
    mid, contact = msg["id"], msg["contact_id"]
    if action == "opt_out":
        _suppress(db, contact)
        return dict(view(db), id=mid, draft_id=None, status="opted_out")
    if action == "approve_simulated":
        draft = _draft(db, mid, payload["draft_id"])
        if msg["scope"] != DEMO or draft["contact_id"] != contact:
            raise ValueError("Only fictional recipients can be simulated.")
        if draft["status"] == "simulated":
            return dict(view(db), id=draft["id"], draft_id=draft["id"], status="simulated")
    now = int(time.time())
    reason = _reason(msg, _permission(db, msg), now)
    if reason:
        raise ValueError(reason)
    if action == "draft":
        text = _text(payload["text"])
        active = db.execute("""SELECT id,text FROM wa_messages
            WHERE reply_to=? AND status='draft'""", (mid,)).fetchone()
        if active and active[1] == text:
            draft_id = active[0]
        else:
            if active:
                db.execute("UPDATE wa_messages SET status='superseded' WHERE id=?", (active[0],))
            draft_id = db.execute("""INSERT INTO wa_messages(contact_id,reply_to,text,at,status)
                VALUES(?,?,?,?,'draft')""", (contact, mid, text, now)).lastrowid
        status = "draft"
    else:
        draft_id, status = draft["id"], "simulated"
        db.execute("""UPDATE wa_messages SET status='simulated', reviewed_at=?
            WHERE id=? AND status='draft'""", (now, draft_id))
    return dict(view(db), id=draft_id, draft_id=draft_id, status=status)


# Optional server-side integration. Not registered on the prototype server.

def verify_challenge(query, *, verify_token):
    """For Meta's GET handshake. Return verbatim plain text on success only."""
    supplied = query.get("hub.verify_token") if isinstance(query, dict) else None
    challenge = query.get("hub.challenge") if isinstance(query, dict) else None
    if (not isinstance(verify_token, str) or not verify_token or not isinstance(supplied, str)
            or not hmac.compare_digest(supplied.encode(), verify_token.encode())
            or query.get("hub.mode") != "subscribe" or not isinstance(challenge, str)
            or not 0 < len(challenge) <= 512 or not challenge.isprintable()):
        raise ValueError("Invalid webhook verification.")
    return challenge


def _scope(waba_id, phone_number_id):
    if not all(isinstance(x, str) and re.fullmatch(r"[0-9]{1,30}", x)
               for x in (waba_id, phone_number_id)):
        raise ValueError("Invalid business configuration.")
    return f"{waba_id}:{phone_number_id}"


def _wamid(value):
    if not isinstance(value, str) or not re.fullmatch(r"wamid\.[a-zA-Z0-9_./+=-]{1,512}", value):
        raise ValueError("Invalid WhatsApp message identifier.")
    return value


def _party(value):
    if not isinstance(value, str) or not re.fullmatch(r"[1-9][0-9]{5,14}|[A-Z]{2}\.[0-9]{1,32}", value):
        raise ValueError("Unsupported WhatsApp recipient.")
    return value


def _events(data, waba_id, phone_number_id):
    if data["object"] != "whatsapp_business_account" or not data["entry"]:
        raise ValueError
    for entry in data["entry"]:
        if entry["id"] != waba_id:
            raise ValueError
        for change in entry["changes"]:
            if change["field"] != "messages":
                continue
            value = change["value"]
            if (value["messaging_product"] != "whatsapp" or
                    value["metadata"]["phone_number_id"] != phone_number_id):
                raise ValueError
            for kind in ("messages", "statuses"):
                for item in value.get(kind, []):
                    ref = _wamid(item["id"])
                    if not re.fullmatch(r"[0-9]{1,11}", item["timestamp"]):
                        raise ValueError
                    at = int(item["timestamp"])
                    if kind == "statuses":
                        if item["status"] in ("sent", "delivered", "read", "failed"):
                            yield "status", ref, at, item["status"], None
                    elif "group_id" not in item:
                        party = _party(item.get("from_user_id") or item.get("from"))
                        text = None
                        if item["type"] == "text":
                            text = _text(item["text"]["body"].replace("\r\n", "\n"))
                        yield "inbound", ref, at, party, text


def _sync_status(db, scope, ref):
    # Receipts can arrive before the HTTP response or out of order. Delivery
    # evidence outranks 'sent'; a late 'sent' can never undo a read receipt.
    latest = db.execute("""SELECT status FROM wa_receipts WHERE scope=? AND external_id=?
        ORDER BY CASE status WHEN 'read' THEN 4 WHEN 'delivered' THEN 3
        WHEN 'failed' THEN 2 ELSE 1 END DESC LIMIT 1""", (scope, ref)).fetchone()
    if latest:
        db.execute("""UPDATE wa_messages SET status=? WHERE external_id=? AND
            reply_to IS NOT NULL AND contact_id IN (SELECT id FROM wa_contacts WHERE scope=?)""",
                   (latest[0], ref, scope))


def ingest_webhook(db, raw, signature, *, app_secret, waba_id, phone_number_id):
    """Validate the *unmodified* bytes and the entire batch before any mutation.

    Return the number of new events. Commit before returning HTTP 200, including
    when this is a replay (0). Reject invalid requests without logging bodies.
    """
    scope = _scope(waba_id, phone_number_id)
    if (not isinstance(raw, bytes) or not 0 < len(raw) <= 3_000_000
            or not isinstance(app_secret, str) or not app_secret or not isinstance(signature, str)
            or not re.fullmatch(r"sha256=[0-9a-f]{64}", signature)
            or not hmac.compare_digest(hmac.new(app_secret.encode(), raw, "sha256").hexdigest(),
                                       signature[7:])):
        raise ValueError("Invalid webhook signature or size.")
    try:
        events = list(_events(json.loads(raw.decode("utf-8")), waba_id, phone_number_id))
        if len(events) > 1000:
            raise ValueError
    except (KeyError, TypeError, ValueError, AttributeError, RecursionError):
        raise ValueError("Invalid WhatsApp event batch or destination.") from None
    _write_lock(db)
    count = 0
    for kind, ref, at, value, text in events:
        if kind == "inbound":
            count += _receive(db, scope, value, ref, at, text)
        else:
            count += db.execute("""INSERT OR IGNORE INTO wa_receipts(scope,external_id,status,at)
                VALUES (?,?,?,?)""", (scope, ref, value, at)).rowcount
            _sync_status(db, scope, ref)
    return count


@dataclass(frozen=True)
class CloudAPI:
    """Trusted service configuration only. Never construct this from JSON input."""
    waba_id: str
    phone_number_id: str
    version: str
    token: str = field(repr=False)
    enabled: bool = False


def _post_text(config, recipient, text):
    target = "recipient" if "." in recipient else "to"
    body = json.dumps({"messaging_product": "whatsapp", "recipient_type": "individual",
                       target: recipient, "type": "text",
                       "text": {"body": text, "preview_url": False}}).encode()
    # Fixed HTTPS host and no redirect following; don't log requests or errors.
    client = http.client.HTTPSConnection("graph.facebook.com", timeout=10)
    try:
        client.request("POST", f"/{config.version}/{config.phone_number_id}/messages", body,
                       {"Authorization": "Bearer " + config.token, "Content-Type": "application/json"})
        response = client.getresponse()
        if 400 <= response.status < 500:
            return "failed", None
        if not 200 <= response.status < 300:
            return "unknown", None
        result = json.loads(response.read(64_000))
        return "accepted", _wamid(result["messages"][0]["id"])
    finally:
        client.close()


def send_reviewed(db, config, *, message_id, draft_id, reviewed_recipient,
                  reviewed_text, owner_approved=False):
    """Opt-in backend adapter only. Never called by the prototype or MCP.

    A future authenticated owner-only service must verify approval of this exact
    preview. A persisted claim prevents automatic retry after a timeout/crash.
    """
    if (not isinstance(config, CloudAPI) or config.enabled is not True or owner_approved is not True
            or not isinstance(config.token, str) or not re.fullmatch(r"[!-~]+", config.token)
            or not isinstance(config.version, str) or not re.fullmatch(r"v[0-9]{1,3}\.0", config.version)):
        raise ValueError("Live WhatsApp is disabled or not approved.")
    scope = _scope(config.waba_id, config.phone_number_id)
    if db.in_transaction:
        raise ValueError("Use a dedicated connection for delivery.")
    with db:
        _write_lock(db)
        msg = _inbound(db, message_id)
        draft = _draft(db, message_id, draft_id)
        if (msg["scope"] != scope or draft["contact_id"] != msg["contact_id"]
                or draft["status"] != "draft" or draft["text"] != reviewed_text
                or msg["recipient"] != _party(reviewed_recipient)):
            raise ValueError("Recipient, message, account or approval changed.")
        now = int(time.time())
        reason = _reason(msg, _permission(db, msg), now)
        if reason:
            raise ValueError(reason)
        db.execute("UPDATE wa_messages SET status='dispatching', reviewed_at=? WHERE id=?",
                   (now, draft_id))
    try:
        status, ref = _post_text(config, reviewed_recipient, reviewed_text)
    except (OSError, http.client.HTTPException, ValueError, TypeError, IndexError, KeyError, RecursionError):
        status, ref = "unknown", None
    with db:
        db.execute("UPDATE wa_messages SET status=?,external_id=? WHERE id=?", (status, ref, draft_id))
        if ref:
            _sync_status(db, scope, ref)
        return db.execute("SELECT status FROM wa_messages WHERE id=?", (draft_id,)).fetchone()[0]
