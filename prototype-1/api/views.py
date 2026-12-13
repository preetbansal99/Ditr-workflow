"""Read-only projections for DITR's authenticated owner dashboard.

One view = one SQLite snapshot. All amounts stay in integer paise until display.
No external lead IDs, import tokens, draft text, receipt references or account
details cross the boundary. Dates shown here are local to India.
"""
from datetime import date, datetime, timedelta
import re

from solo_demo import ads, ledger


def _today():
    return datetime.now(ads.IST).date().isoformat()


def _money(paise):
    if paise is None:
        return "Not reported"
    whole, fraction = divmod(paise, 100)
    return f"₹{whole:,}" + (f".{fraction:02d}" if fraction else "")


def _label(value):
    # Free-text labels in legacy imports or ad drafts may include contact details.
    if "@" in value or re.search(r"(?<!\d)(?:\d[\s().+-]*){7,13}(?!\d)", value):
        return "Private label"
    return value


def _sheet(title, subtitle, stats, columns, rows, **extras):
    return {
        "title": title, "subtitle": subtitle,
        "stats": [{"label": k, "value": v, "note": n} for k, v, n in stats],
        "columns": [{"key": k, "label": v} for k, v in columns.items()],
        "rows": rows, **extras,
    }


def _count(db, sql, params=()):
    return db.execute(sql, params).fetchone()[0]


_OPEN = "status NOT IN ('closed','enrolled') AND permission != 'opted_out'"
_SCHEDULED = _OPEN + " AND permission='allowed' AND followup != ''"


def _leads(db, today):
    rows = []
    for r in db.execute("""SELECT id, name, course, source, status, permission, followup, received_on
                            FROM leads ORDER BY received_on DESC, id DESC"""):
        eligible = r["permission"] == "allowed" and r["status"] not in ("closed", "enrolled")
        rows.append({
            "id": r["id"], "name": _label(r["name"]), "course": _label(r["course"]),
            "source": "WhatsApp" if r["source"] == "whatsapp" else r["source"].title(),
            "status": r["status"].title(), "permission": r["permission"].replace("_", " ").capitalize(),
            "followup": r["followup"] if eligible else "", "received_on": r["received_on"],
        })
    return _sheet("Leads", "Permission and stage are separate. Only permitted, open leads can be scheduled.", [
        ("Open leads", _count(db, f"SELECT count(*) FROM leads WHERE {_OPEN}"), "Excludes opt-outs"),
        ("Due follow-ups", sum(bool(r["followup"]) and r["followup"] <= today for r in rows), "Includes overdue"),
        ("Needs permission", _count(db, f"SELECT count(*) FROM leads WHERE {_OPEN} AND permission='unknown'"), "Open leads"),
        ("Opted out", sum(r["permission"] == "Opted out" for r in rows), "Do not contact"),
    ], {"id": "ID", "name": "Lead", "course": "Course", "source": "Source", "status": "Stage",
        "permission": "Permission", "followup": "Follow-up", "received_on": "Received"}, rows)


def _calendar(db, today):
    rows = [{
        "id": r["id"], "followup": r["followup"], "name": _label(r["name"]),
        "course": _label(r["course"]), "stage": r["status"].title(),
        "status": "Overdue" if r["followup"] < today else "Today" if r["followup"] == today else "Upcoming",
    } for r in db.execute(f"""SELECT id, name, course, status, followup FROM leads
                               WHERE {_SCHEDULED} ORDER BY followup, id""")]
    return _sheet("Schedule", "Open enquiries with permission. All follow-up dates are in IST.", [
        ("Today", sum(r["status"] == "Today" for r in rows), today),
        ("Overdue", sum(r["status"] == "Overdue" for r in rows), "Before today"),
        ("Upcoming", sum(r["status"] == "Upcoming" for r in rows), "After today"),
        ("Unscheduled", _count(db, f"SELECT count(*) FROM leads WHERE {_OPEN} AND permission='allowed' AND followup=''"),
         "Open with permission"),
    ], {"followup": "Follow-up", "name": "Lead", "course": "Course", "status": "Timing", "stage": "Stage"}, rows)


def _totals(db, seats):
    pending, amount = db.execute("""SELECT count(*), coalesce(sum(amount_paise),0)
                                    FROM receipts WHERE status='pending'""").fetchone()
    return {
        "students": len({s["student_id"] for s in seats}), "enrollments": len(seats),
        "verified_paise": sum(s["paid_paise"] for s in seats),
        "due_paise": sum(s["due_paise"] for s in seats),
        "credit_paise": sum(s["credit_paise"] for s in seats),
        "pending_paise": amount, "pending_count": pending,
        "outgoing_paise": _count(db, "SELECT coalesce(sum(amount_paise),0) FROM expenses"),
    }


def _fees(db, today):
    seats = ledger.snapshot(db)
    totals = _totals(db, seats)
    receipts, pending = [], {}
    for r in db.execute("""SELECT id, enrollment_id, amount_paise, paid_at, status FROM receipts ORDER BY id DESC"""):
        eid = r["enrollment_id"]
        if r["status"] == "pending":
            pending[eid] = pending.get(eid, 0) + r["amount_paise"]
        receipts.append({"id": r["id"], "enrollment_id": eid, "amount": _money(r["amount_paise"]),
                         "paid_at": r["paid_at"], "status": r["status"].title()})
    expenses = [{"id": r["id"], "payee": _label(r["payee"]), "category": _label(r["category"]),
                 "amount": _money(r["amount_paise"]), "paid_on": r["paid_on"]}
                for r in db.execute("""SELECT id, payee, category, amount_paise, paid_on FROM expenses
                                        ORDER BY paid_on DESC, id DESC""")]
    rows = [{
        "id": s["id"], "student_id": s["student_id"], "name": _label(s["student_name"]),
        "course": _label(s["course"]), "fee": _money(s["fee_paise"]),
        "verified": _money(s["paid_paise"]), "pending": _money(pending.get(s["id"], 0)),
        "due": _money(s["due_paise"]), "credit": _money(s["credit_paise"]),
        "status": "Due" if s["due_paise"] else "Credit" if s["credit_paise"] else "Paid",
    } for s in seats]
    return _sheet("Students & fees", "Only bank-matched receipts reduce a balance. Expenses are separate.", [
        ("Verified", _money(totals["verified_paise"]), f'{totals["students"]} students · {len(rows)} enrollments'),
        ("Outstanding", _money(totals["due_paise"]), "Across enrollments"),
        ("Pending review", _money(totals["pending_paise"]), f'{totals["pending_count"]} receipts · not credited'),
        ("Paid out", _money(totals["outgoing_paise"]), "Recorded expenses"),
    ], {"id": "Enrollment", "name": "Student", "course": "Course", "fee": "Agreed", "verified": "Verified",
        "pending": "Pending", "due": "Due", "credit": "Credit", "status": "Balance"}, rows,
        receipts=receipts, expenses=expenses, totals=totals)


def _campaign(r):
    return {
        "campaign": _label(r["campaign_id"]), "day": r["day"], "spend": _money(r["spend_paise"]),
        "leads": r["lead_count"], "qualified": r["qualified_count"], "enrollments": r["enrollment_count"],
        "verified": _money(r["verified_fee_paise"]),
        "cpl": _money(r["cost_per_lead_paise"]) if r["cost_per_lead_paise"] is not None else "—",
    }


def _ads(db, today):
    cohorts = ads.snapshot(db)
    rows = [_campaign(r) for r in cohorts]
    drafts = [{"campaign": _label(r["campaign_id"]), "name": _label(r["name"]),
               "channel": ads.CHANNELS[r["channel"]], "budget": _money(r["budget_paise"])}
              for r in db.execute("SELECT campaign_id,name,channel,budget_paise FROM ad_drafts ORDER BY campaign_id")]
    unmatched = _count(db, "SELECT count(*) FROM leads WHERE source='meta' AND trim(campaign_id)='' AND received_on<=?", (today,))
    reports = [r["spend_paise"] for r in cohorts if r["spend_paise"] is not None]
    missing = sum(r["lead_count"] for r in cohorts if r["spend_paise"] is None)
    return _sheet("Meta ads", "Grouped by lead date and campaign, with outcomes to date. Reports are not payments.", [
        ("Daily baseline", _money(ads.BASELINE_PAISE), "Reference only · all campaigns"),
        ("Reported spend", _money(sum(reports) if reports else None), f"{missing} leads without a spend report"),
        ("Campaign leads", sum(r["leads"] for r in rows), f"{unmatched} more without a campaign"),
        ("Enrollments", sum(r["enrollments"] for r in rows), "From campaign leads"),
    ], {"campaign": "Campaign", "day": "Date", "spend": "Reported spend", "leads": "Leads",
        "qualified": "Qualified", "enrollments": "Enrollments", "verified": "Verified fees", "cpl": "Cost / lead"},
        rows, drafts=drafts)


# Only UTC timestamps are converted. enrolled_on is already an IST date; the
# ledger has no time-of-day for that event. Receipt rows reflect current status
# (there is no rejection timestamp), not a made-up immutable audit trail.
_ACTIVITY = """
SELECT datetime(created_at,'+330 minutes') AS stamp, 'Lead' AS kind, lead_id AS item,
       NULL AS amount, CASE WHEN kind LIKE 'import:%' THEN 'import' ELSE kind END AS state,
       id AS seq FROM lead_events WHERE kind!='enrolled'
UNION ALL SELECT enrolled_on,'Enrollment',id,fee_paise,'agreed',id FROM enrollments
UNION ALL SELECT datetime(coalesce(verified_at,created_at),'+330 minutes'),'Receipt',id,
                 amount_paise,status,id FROM receipts
UNION ALL SELECT datetime(created_at,'+330 minutes'),'Expense',id,amount_paise,'recorded',id FROM expenses
UNION ALL SELECT datetime(updated_at,'+330 minutes'),'Spend report',campaign_id,spend_paise,day,0 FROM ad_spend
UNION ALL SELECT datetime(updated_at,'+330 minutes'),'Ad draft',campaign_id,budget_paise,'draft',0 FROM ad_drafts
ORDER BY stamp DESC, seq DESC, kind, item DESC LIMIT ?
"""
_EVENT_COLUMNS = {"when": "Date · IST", "kind": "Type", "label": "Record", "detail": "Details", "status": "Status"}


def _recent(db, limit):
    rows = []
    for r in db.execute(_ACTIVITY, (limit,)):
        kind, item, state = r["kind"], r["item"], r["state"]
        label = f"{kind} #{item}"
        detail, status = _money(r["amount"]), state.title()
        if kind == "Lead":
            # An imported event's kind contains a private import token. Only
            # human-readable, known events may be shown, never the raw string.
            detail, status = {
                "created": ("Manual entry", "Added"), "import": ("CSV intake", "Imported"),
                "permission_reviewed": ("Permission reviewed", "Allowed"),
                "opted_out": ("Follow-up blocked", "Opted out"),
            }.get(state, ("Lead updated", "Updated"))
            if re.fullmatch("stage:(new|contacted|qualified|closed)(:scheduled)?", state):
                detail = "Follow-up scheduled" if state.endswith(":scheduled") else "Stage updated"
                status = state.split(":")[1].title()
        elif kind == "Spend report":
            label, detail, status = _label(item), f"{state} · {detail}", "Reported"
        elif kind == "Ad draft":
            label, detail = _label(item), f"{detail} budget"
        rows.append({"when": r["stamp"][:16], "kind": kind, "label": label, "detail": detail, "status": status})
    return rows


def _activity(db, today):
    rows = _recent(db, 100)
    return _sheet("Activity", "Latest 100 events and records in IST. Receipts show their current review status.", [
        ("Lead events", _count(db, "SELECT count(*) FROM lead_events WHERE kind!='enrolled'"), "All time"),
        ("Enrollments", _count(db, "SELECT count(*) FROM enrollments"), "All time"),
        ("Receipts", _count(db, "SELECT count(*) FROM receipts"), "All statuses"),
        ("Expenses", _count(db, "SELECT count(*) FROM expenses"), "Recorded locally"),
    ], _EVENT_COLUMNS, rows)


def _trend(db, today):
    last = date.fromisoformat(today)
    days = {(last - timedelta(days=i)).isoformat(): {"meta": 0, "other": 0} for i in range(7, -1, -1)}
    for day, meta, total in db.execute("""SELECT received_on, sum(source='meta'), count(*) FROM leads
                                          WHERE received_on BETWEEN ? AND ? GROUP BY received_on""",
                                       (next(iter(days)), today)):
        if day in days:
            days[day] = {"meta": meta, "other": total - meta}
    return [{"day": day, **counts} for day, counts in days.items()]


def _overview(db, today):
    totals = _totals(db, ledger.snapshot(db))
    reported = _count(db, "SELECT sum(spend_paise) FROM ad_spend WHERE day=?", (today,))
    totals.update(
        open_leads=_count(db, f"SELECT count(*) FROM leads WHERE {_OPEN}"),
        due_followups=_count(db, f"SELECT count(*) FROM leads WHERE {_SCHEDULED} AND followup<=?", (today,)),
        reported_today_paise=reported, baseline_paise=ads.BASELINE_PAISE,
    )
    primary = {k.removesuffix("_paise"): _money(v) for k, v in totals.items() if k.endswith("_paise")}
    return _sheet("Overview", "Admissions, follow-ups and verified fees at a glance.", [
        ("Open leads", totals["open_leads"], "Excludes opt-outs"),
        ("Due follow-ups", totals["due_followups"], "Today and overdue"),
        ("Students", totals["students"], f'{totals["enrollments"]} enrollments'),
        ("Pending receipts", totals["pending_count"], f'{primary["pending"]} awaiting review'),
    ], _EVENT_COLUMNS, _recent(db, 8), primary={**primary, **totals}, trend=_trend(db, today),
        campaigns=[_campaign(r) for r in ads.snapshot(db)[:6]])


def _settings(db, today):
    return _sheet("Settings", "Personal workspace. No external account connection is implied.", [
        ("Currency", "INR", "Stored in paise"), ("Time zone", "IST", "UTC +05:30"),
        ("Leads", _count(db, "SELECT count(*) FROM leads"), "All stages"),
        ("Enrollments", _count(db, "SELECT count(*) FROM enrollments"), "Across courses"),
    ], {"label": "Service", "value": "Mode", "note": "Scope"}, [
        {"label": "ChatGPT", "value": "Not connected", "note": "Read-only tools require separate setup."},
        {"label": "WhatsApp", "value": "Simulation", "note": "No messages leave the workspace."},
        {"label": "Meta ads", "value": "Manual", "note": "Reports and drafts only. No campaign changes."},
        {"label": "Fee review", "value": "Manual", "note": "Verify credits independently. No bank connection."},
    ])


_VIEWS = {"overview": _overview, "activity": _activity, "leads": _leads, "calendar": _calendar,
          "fees": _fees, "ads": _ads, "settings": _settings}


def view(db, tab):
    """Return a JSON-safe read model; the caller authenticates the owner."""
    if not isinstance(tab, str) or tab not in _VIEWS:
        raise ValueError("Unknown dashboard tab.")
    today = _today()
    # Don't commit or cancel an outer transaction owned by an action handler.
    db.execute("SAVEPOINT dashboard_view")
    try:
        return {"as_of": today, **_VIEWS[tab](db, today)}
    finally:
        db.execute("RELEASE dashboard_view")
