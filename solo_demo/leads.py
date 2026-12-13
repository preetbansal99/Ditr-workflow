"""Owner-reviewed synthetic lead inbox. The app owns the transaction and CSRF."""
import csv
import hashlib
import io
import json
import re
import secrets
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from html import escape

SOURCES = ("manual", "meta", "website", "whatsapp", "unknown")
STAGES = ("new", "contacted", "qualified", "closed")
PERMISSIONS = ("unknown", "allowed", "opted_out")
FIELDS = ("source", "external_id", "name", "course", "permission", "received_on", "campaign_id")
IST = timezone(timedelta(hours=5, minutes=30))
SAMPLE = ",".join(FIELDS) + """
meta,M-004,Learner 04,Course A,allowed,2026-12-13,demo-meta
unknown,U-005,Learner 05,Course B,unknown,2026-12-13,
meta,M-001,Learner 01,Course A,allowed,2026-12-12,demo-meta"""


def init(db):
    db.execute("""CREATE TABLE IF NOT EXISTS leads (
        id INTEGER PRIMARY KEY, name TEXT NOT NULL, course TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT 'new' CHECK(status IN ('new','contacted','qualified','enrolled','closed')),
        permission TEXT NOT NULL CHECK(permission IN ('unknown','allowed','opted_out')),
        source TEXT NOT NULL, followup TEXT NOT NULL DEFAULT '',
        external_id TEXT NOT NULL, campaign_id TEXT NOT NULL DEFAULT '', received_on TEXT NOT NULL,
        UNIQUE(source,external_id))""")
    db.execute("""CREATE TABLE IF NOT EXISTS lead_events (
        id INTEGER PRIMARY KEY, lead_id INTEGER NOT NULL REFERENCES leads(id),
        kind TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)""")
    db.execute("""CREATE TABLE IF NOT EXISTS lead_imports (
        batch_id TEXT PRIMARY KEY, digest TEXT NOT NULL, receipt TEXT NOT NULL,
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)""")
    # A single owner may have one pending preview. Never store the raw CSV.
    db.execute("""CREATE TABLE IF NOT EXISTS lead_preview (
        slot INTEGER PRIMARY KEY CHECK(slot=1), batch_id TEXT NOT NULL,
        digest TEXT NOT NULL, review TEXT NOT NULL)""")
    db.executemany("""INSERT OR IGNORE INTO leads
        (id,name,course,status,permission,source,followup,external_id,campaign_id,received_on)
        VALUES (?,?,?,?,?,?,?,?,?,?)""", [
        (1, "Learner 01", "Course A", "enrolled", "allowed", "meta", "", "M-001", "demo-meta", "2026-12-12"),
        (2, "Learner 02", "Course A", "qualified", "allowed", "meta", "2026-12-13", "M-002", "demo-meta", "2026-12-12"),
        (3, "Learner 03", "Course B", "new", "unknown", "unknown", "", "U-003", "", "2026-12-13"),
    ])


def _day(value):
    try:
        if date.fromisoformat(value).isoformat() == value:
            return value
    except (TypeError, ValueError):
        pass
    raise ValueError("Use a valid date in YYYY-MM-DD format.")


def _clean(raw):
    row = {k: raw.get(k, "").strip() for k in FIELDS}
    for key in ("name", "course"):
        val = row[key]
        if not 1 <= len(val) <= 60 or not val.isprintable() or val[0] in "=+-@" or "@" in val or re.search(r"\d{7}", val):
            raise ValueError("Use short fictional labels for learner and course, not contact details or formulas.")
    for key in ("external_id", "campaign_id"):
        val = row[key]
        if key == "campaign_id" and not val:
            continue
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,59}", val) or re.fullmatch(r"\d+(?:\.\d+)?[Ee][+-]?\d+", val):
            raise ValueError("Use the original text ID, e.g. M-007, not a missing or rounded ID.")
    row["source"] = row["source"].lower() or "unknown"
    row["permission"] = row["permission"].lower() or "unknown"
    if row["source"] not in SOURCES or row["permission"] not in PERMISSIONS:
        raise ValueError("Unrecognized source or permission. Use unknown if unsure.")
    if row["source"] != "meta" and row["campaign_id"]:
        raise ValueError("Only a confirmed Meta source can carry a campaign ID.")
    _day(row["received_on"])
    return row


def _event(db, lead_id, kind):
    db.execute("INSERT INTO lead_events(lead_id,kind) VALUES (?,?)", (lead_id, kind))


def _insert(db, row, kind):
    cur = db.execute("""INSERT INTO leads(source,external_id,name,course,permission,received_on,campaign_id)
        VALUES (:source,:external_id,:name,:course,:permission,:received_on,:campaign_id)""", row)
    _event(db, cur.lastrowid, kind)
    return cur.lastrowid


def _existing(db, row):
    return db.execute("SELECT * FROM leads WHERE source=:source AND external_id=:external_id", row).fetchone()


def _suppress(db, lead_id):
    db.execute("UPDATE leads SET permission='opted_out',followup='' WHERE id=?", (lead_id,))
    _event(db, lead_id, "opted_out")


def _review(db, rows):
    """Determine the exact changes before confirmation. Opt-out wins for each stable ID."""
    groups = defaultdict(list)
    for item in rows:
        r = item.get("record")
        if r:
            groups[r["source"], r["external_id"]].append(item)
    for items in groups.values():
        chosen = next((i for i in items if i["record"]["permission"] == "opted_out"), items[0])
        row = chosen["record"]
        existing = _existing(db, row)
        for item in items:
            item["result"] = "duplicate"
        if existing:
            if row["permission"] == "opted_out" and existing["permission"] != "opted_out":
                chosen["result"] = "suppress"
            elif any(any(existing[k] != i["record"][k] for k in FIELDS) for i in items):
                chosen["result"] = "conflict"
        elif any(i["record"] != row for i in items) and row["permission"] != "opted_out":
            for item in items:
                item["result"] = "conflict"
        else:
            chosen["result"] = "add" if row["permission"] == "allowed" else "blocked"
    return rows


def _summary(rows):
    counts = [i["result"] for i in rows]
    return (f"{len(rows)} rows: {counts.count('add')} allowed, {counts.count('blocked')} blocked, "
            f"{counts.count('suppress')} opt-out updates, {counts.count('duplicate')} duplicates, "
            f"{counts.count('conflict')} conflicts, {counts.count('invalid')} invalid.")


def _preview(db, text):
    if len(text.encode("utf-8")) > 48_000 or not text.strip():
        raise ValueError("Paste a nonempty sample CSV up to 48 KB.")
    reader = csv.reader(io.StringIO(text.lstrip("\ufeff"), newline=""), strict=True)
    rows = []
    try:
        header = [k.strip() for k in next(reader, [])]
        if sorted(header) != sorted(FIELDS):
            raise ValueError("Use the seven sample CSV headings exactly once each.")
        for cells in reader:
            if not cells:
                continue
            if len(rows) >= 100:
                raise ValueError("Preview up to 100 rows at a time.")
            try:
                if len(cells) != len(header):
                    raise ValueError("Wrong number of columns.")
                rows.append({"line": reader.line_num, "record": _clean(dict(zip(header, cells)))})
            except ValueError as exc:
                rows.append({"line": reader.line_num, "result": "invalid", "reason": str(exc)})
    except csv.Error as exc:
        raise ValueError("Invalid CSV quoting; check your sample.") from exc
    if not rows:
        raise ValueError("Add at least one data row below the header.")
    _review(db, rows)
    db.execute("INSERT OR REPLACE INTO lead_preview VALUES (1,?,?,?)", (
        secrets.token_hex(16), hashlib.sha256(text.encode()).hexdigest(), json.dumps(rows)))
    return "Preview only. No leads changed. " + _summary(rows)


def _finish(db, token, discard=False):
    pending = db.execute("SELECT * FROM lead_preview WHERE batch_id=?", (token,)).fetchone()
    if not pending:
        raise ValueError("This preview was replaced or already handled. Review the current list.")
    if discard:
        db.execute("DELETE FROM lead_preview WHERE batch_id=?", (token,))
        return "Preview discarded. No leads changed."
    rows = json.loads(pending["review"])
    if _review(db, json.loads(pending["review"])) != rows:
        raise ValueError("The inbox changed. Preview the CSV again before confirming.")
    for item in rows:
        if item["result"] in ("add", "blocked"):
            _insert(db, item["record"], "import:" + token)
        elif item["result"] == "suppress":
            _suppress(db, _existing(db, item["record"])["id"])
    summary = _summary(rows)
    db.execute("INSERT INTO lead_imports(batch_id,digest,receipt) VALUES (?,?,?)", (token, pending["digest"], summary))
    db.execute("DELETE FROM lead_preview WHERE batch_id=?", (token,))
    return "Import confirmed. " + summary


def post(db, form):
    action = form.get("action")
    if action == "preview":
        return _preview(db, form.get("csv", ""))
    if action in ("confirm", "discard"):
        return _finish(db, form.get("batch_id", ""), action == "discard")
    if action == "add":
        row = _clean({"source": "manual", "received_on": datetime.now(IST).date().isoformat(), **form})
        if _existing(db, row):
            raise ValueError("Duplicate source and ID. Review the existing lead; no changes made.")
        return f"Lead #{_insert(db, row, 'created')} added. No message sent."
    lead = db.execute("SELECT * FROM leads WHERE id=?", (form.get("id", ""),)).fetchone()
    if not lead:
        raise ValueError("Select a lead in the inbox.")
    key = lead["id"]
    if action == "optout":
        if lead["permission"] != "opted_out":
            _suppress(db, key)
        return f"Lead #{key} opted out. Follow-up cleared."
    if lead["permission"] == "opted_out":
        raise ValueError("This lead opted out. Follow-up is blocked.")
    if action == "permit" and lead["permission"] == "unknown" and form.get("reviewed") == "yes":
        db.execute("UPDATE leads SET permission='allowed' WHERE id=?", (key,))
        _event(db, key, "permission_reviewed")
        return f"Demo permission confirmed for lead #{key}."
    if action != "update" or lead["status"] == "enrolled":
        raise ValueError("Use an available action, and confirm any required checks.")
    stage = form.get("status", lead["status"])
    followup = form.get("followup", lead["followup"]).strip() if stage != "closed" else ""
    if stage not in STAGES:
        raise ValueError("Use Students & fees to create an enrollment.")
    if (stage == "contacted" or followup) and lead["permission"] != "allowed":
        raise ValueError("Confirm permission before recording contact or scheduling a follow-up.")
    if followup and _day(followup) < lead["received_on"]:
        raise ValueError("The follow-up cannot precede the enquiry.")
    db.execute("UPDATE leads SET status=?,followup=? WHERE id=?", (stage, followup, key))
    _event(db, key, "stage:" + stage + (":scheduled" if followup else ""))
    return f"Lead #{key} updated. No message sent."


def _form(action, fields, button, key=None):
    hidden = f'<input type="hidden" name="id" value="{key}">' if key else ""
    return (f'<form action="/leads" method="post"><input type="hidden" name="action" value="{action}">'
            f'{hidden}{fields} <button>{escape(button)}</button></form>')


def _options(values, selected=""):
    return "".join(f'<option value="{v}"{" selected" if v == selected else ""}>{v.replace("_", " ").title()}</option>' for v in values)


def _pending(db):
    preview = db.execute("SELECT * FROM lead_preview").fetchone()
    if not preview:
        return ""
    rows = json.loads(preview["review"])
    parts = []
    for item in rows:
        details = " · ".join(item["record"][k] for k in FIELDS if item["record"][k]) if "record" in item else item["reason"]
        parts.append(f'<tr><td>{item["line"]}</td><td>{item["result"]}</td><td>{escape(details)}</td></tr>')
    token = f'<input type="hidden" name="batch_id" value="{escape(preview["batch_id"])}">'
    return f"""<section><h2>Review import</h2><p>{_summary(rows)}</p>
    <p>Add and blocked rows will be saved. Suppress clears an existing follow-up and records an opt-out.
    Duplicates, conflicts and invalid rows are skipped. Correct skipped entries before retrying.</p>
    <div class="table-scroll"><table><thead><tr><th>Line</th><th>Result</th><th>Details</th></tr></thead>
    <tbody>{"".join(parts)}</tbody></table></div>
    {_form("confirm", token, "Confirm import")}{_form("discard", token, "Discard preview")}</section>"""


def _lead(r, today):
    key, status, permission = r["id"], r["status"], r["permission"]
    when = r["followup"]
    due = "Due · " if when and when <= today and permission == "allowed" and status not in ("closed", "enrolled") else ""
    controls = ""
    if permission != "opted_out":
        if permission == "unknown":
            controls += _form("permit", '<label><input type="checkbox" name="reviewed" value="yes" required>I checked demo permission</label>', "Confirm permission", key)
        if status != "enrolled":
            choices = STAGES if permission == "allowed" else ("new", "qualified", "closed")
            fields = f'<label>Stage<select name="status">{_options(choices, status)}</select></label>'
            if permission == "allowed":
                fields += f'<label>Follow-up date<input type="date" name="followup" min="{escape(r["received_on"])}" value="{escape(when)}"></label>'
            controls += _form("update", fields, "Save changes", key)
        controls += _form("optout", "", "Record opt-out", key)
    else:
        controls = "<p>Opted out. Follow-ups are blocked.</p>"
    label = " · ".join(filter(None, (r["name"], r["course"], status.title(), permission.replace("_", " ").title(), when)))
    info = " · ".join(filter(None, (r["source"].title(), r["external_id"], r["campaign_id"], r["received_on"])))
    return f'<details><summary>{due}#{key} · {escape(label)}</summary><p>{escape(info)}</p>{controls}</details>'


def render(db):
    today = datetime.now(IST).date().isoformat()
    rows = db.execute("""SELECT * FROM leads ORDER BY
        CASE WHEN status IN ('closed','enrolled') OR permission='opted_out' THEN 3
             WHEN permission='allowed' AND followup!='' AND followup<=? THEN 0
             WHEN permission='allowed' THEN 1 ELSE 2 END, followup, id DESC""", (today,)).fetchall()
    manual = f"""<label>Learner alias<input name="name" placeholder="Learner 07" maxlength="60" required></label>
    <label>Course<input name="course" placeholder="Course A" maxlength="60" required></label>
    <label>Source<select name="source">{_options(SOURCES)}</select></label>
    <label>Source ID<input name="external_id" placeholder="M-007" maxlength="60" required></label>
    <label>Meta campaign ID, if known<input name="campaign_id" placeholder="demo-meta" maxlength="60"></label>
    <label>Received on<input name="received_on" type="date" value="{today}" required></label>
    <label>Permission<select name="permission">{_options(PERMISSIONS)}</select></label>"""
    sample = f'<label>Sample CSV<textarea name="csv" rows="6" cols="86" required maxlength="48000">{escape(SAMPLE)}</textarea></label>'
    receipt = db.execute("SELECT * FROM lead_imports ORDER BY rowid DESC LIMIT 1").fetchone()
    last = f'<p>Last confirmed import ({escape(receipt["created_at"])} UTC): {escape(receipt["receipt"])}</p>' if receipt else ""
    return f"""<p class="eyebrow">ADMISSIONS</p><h1>Lead inbox</h1>
    <p class="intro">Open a row to update its stage or set a follow-up. No automatic outreach.
    <a href="/drafts">Review reply drafts</a> or <a href="/ledger">record an enrollment</a>.</p>
    {_pending(db)}
    <section><details><summary>Add an enquiry</summary><p>Use fictional labels only. A source and its ID identify one enquiry. Leave permission unknown without evidence.</p>
    {_form("add", manual, "Add lead")}</details>
    <hr><details><summary>Import a sample CSV</summary>
    <p>Paste up to 100 fictional rows, no names or contact details. Use manual, meta, website, whatsapp or unknown;
    permission is allowed, unknown or opted_out. A new preview replaces the previous one.</p>
    {_form("preview", sample, "Preview import")}</details>{last}</section>
    <section><h2>Enquiries ({len(rows)})</h2><p class="intro">Due first. Unknown permission blocks follow-ups. Opening a row does not contact anyone.</p>
    {"<hr>".join(_lead(r, today) for r in rows)}</section>"""
