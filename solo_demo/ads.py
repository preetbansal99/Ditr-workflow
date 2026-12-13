"""Fictional Meta reports and local drafts. No connector and no live ad mutations."""
import re
from datetime import date, datetime, timedelta, timezone
from html import escape
from itertools import groupby

if __package__:
    from . import ledger
else:
    import ledger


BASELINE_PAISE = 20_000  # Owner's daily reference across campaigns, not an ad setting.
IST = timezone(timedelta(hours=5, minutes=30))
CHANNELS = {"form": "Instant form", "website": "Website", "inbox": "Inbox"}


def init(db):
    db.execute("""CREATE TABLE IF NOT EXISTS ad_spend (
        campaign_id TEXT NOT NULL, day TEXT NOT NULL,
        spend_paise INTEGER NOT NULL CHECK(spend_paise >= 0),
        updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        PRIMARY KEY (campaign_id, day))""")
    db.execute("""CREATE TABLE IF NOT EXISTS ad_drafts (
        campaign_id TEXT PRIMARY KEY NOT NULL, name TEXT NOT NULL,
        budget_paise INTEGER NOT NULL CHECK(budget_paise >= 0),
        channel TEXT NOT NULL CHECK(channel IN ('form','website','inbox')),
        notes TEXT NOT NULL, updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)""")
    db.execute("""INSERT INTO ad_spend(campaign_id, day, spend_paise)
        VALUES ('demo-meta','2026-12-12',18450) ON CONFLICT DO NOTHING""")
    db.execute("""INSERT INTO ad_drafts(campaign_id,name,budget_paise,channel,notes)
        VALUES ('demo-meta','Demo course enquiries',?,'form','Ask which course interests them.')
        ON CONFLICT DO NOTHING""", (BASELINE_PAISE,))


def _amount(raw):
    if not re.fullmatch(r"[0-9]{1,7}(?:\.[0-9]{1,2})?", raw.strip()):
        raise ValueError("Enter a non-negative rupee amount with up to seven digits and two decimals.")
    whole, _, fraction = raw.strip().partition(".")
    return int(whole) * 100 + int(fraction.ljust(2, "0"))


def _rupees(paise):
    if paise is None:
        return "N/A"
    whole, fraction = divmod(paise, 100)
    return f"₹{whole:,}" + (f".{fraction:02d}" if fraction else "")


def _today():
    return datetime.now(IST).date().isoformat()


def post(db, form):
    action = form.get("action")
    cid = form.get("campaign_id", "").strip()
    # Match the CRM's textual ID format, including its spreadsheet-rounding guard.
    if (not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,59}", cid)
            or re.fullmatch(r"\d+(?:\.\d+)?[Ee][+-]?\d+", cid)):
        raise ValueError("Use a short fictional campaign ID such as demo-meta.")
    if action == "draft":
        name = form.get("name", "").strip()
        notes = form.get("notes", "").strip()
        channel = form.get("channel")
        if not 1 <= len(name) <= 80 or len(notes) > 500 or channel not in CHANNELS:
            raise ValueError("Check the draft name, channel and notes.")
        budget = _amount(form.get("budget", ""))
        db.execute("""INSERT INTO ad_drafts(campaign_id,name,budget_paise,channel,notes)
            VALUES (?,?,?,?,?) ON CONFLICT(campaign_id) DO UPDATE SET name=excluded.name,
            budget_paise=excluded.budget_paise, channel=excluded.channel,
            notes=excluded.notes, updated_at=CURRENT_TIMESTAMP""", (cid, name, budget, channel, notes))
        return "Local draft saved. Nothing was sent to Meta."
    if action != "spend":
        raise ValueError("Only local reports and drafts can be saved.")
    day = form.get("day", "")
    try:
        if date.fromisoformat(day).isoformat() != day or day > _today():
            raise ValueError
    except ValueError:
        raise ValueError("Use a valid reporting date up to today (IST).") from None
    amount = _amount(form.get("amount", ""))
    if db.execute("""INSERT INTO ad_spend(campaign_id,day,spend_paise)
                     VALUES (?,?,?) ON CONFLICT DO NOTHING""", (cid, day, amount)).rowcount:
        return "Reported spend saved locally. This is not a payment."
    current = db.execute("SELECT spend_paise FROM ad_spend WHERE campaign_id=? AND day=?",
                         (cid, day)).fetchone()[0]
    if current == amount:
        return "Already recorded. No duplicate spend added."
    if form.get("original_paise") != str(current):
        raise ValueError("That report already exists. Review the saved amount and use Edit in its row.")
    db.execute("""UPDATE ad_spend SET spend_paise=?, updated_at=CURRENT_TIMESTAMP
                  WHERE campaign_id=? AND day=?""", (amount, cid, day))
    return "Reported spend corrected. The daily baseline is unchanged."


def _cost(spend, count):
    if spend is None or not count:
        return None
    return (spend + count // 2) // count


def snapshot(db):
    """Cohort by lead date, with its current outcomes. Never infer missing spend."""
    spend = {(r["campaign_id"], r["day"]): r for r in db.execute("SELECT * FROM ad_spend")}
    groups = {key: [] for key in spend}
    for lead in db.execute("""SELECT id, campaign_id, received_on, status FROM leads
            WHERE source='meta' AND trim(campaign_id)<>'' AND trim(received_on)<>''
            AND received_on<=?""", (_today(),)):
        groups.setdefault((lead["campaign_id"], lead["received_on"]), []).append(lead)
    by_lead = {}
    for seat in ledger.snapshot(db):
        by_lead.setdefault(seat["lead_id"], []).append(seat)

    results = []
    for cid, day in sorted(groups, key=lambda k: (k[1], k[0]), reverse=True):
        record = spend.get((cid, day))
        actual = record["spend_paise"] if record else None
        leads = groups[cid, day]
        seats = [s for lead in leads for s in by_lead.get(lead["id"], [])]
        students = {s["student_id"] for s in seats}
        qualified = sum(lead["status"] in {"qualified", "enrolled"} or lead["id"] in by_lead
                        for lead in leads)
        results.append({
            "campaign_id": cid, "day": day, "spend_paise": actual,
            "updated_at": record["updated_at"] if record else None,
            "lead_count": len(leads), "qualified_count": qualified,
            "enrollment_count": len(seats), "student_count": len(students),
            "verified_fee_paise": sum(s["paid_paise"] for s in seats),
            "cost_per_lead_paise": _cost(actual, len(leads)),
            "cost_per_qualified_paise": _cost(actual, qualified),
            "cost_per_student_paise": _cost(actual, len(students)),
        })
    return results


def _spend_form(row=None):
    amt = row["spend_paise"] if row else None
    if row:
        cid, day = escape(row["campaign_id"]), escape(row["day"])
        fields = f'''<input type="hidden" name="campaign_id" value="{cid}">
            <input type="hidden" name="day" value="{day}">'''
    else:
        fields = f'''<label>Campaign ID <input name="campaign_id" required maxlength="60" placeholder="demo-meta"></label>
            <label>Day (IST) <input type="date" name="day" required max="{_today()}"></label>'''
    if amt is not None:
        fields += f'<input type="hidden" name="original_paise" value="{amt}">'
    value = "" if amt is None else f"{amt//100}.{amt%100:02d}"
    return f'''<form method="post" action="/ads">
        <input type="hidden" name="action" value="spend">{fields}
        <label>Reported spend (₹) <input name="amount" value="{value}" size="10" maxlength="10" inputmode="decimal" required></label>
        <button>{"Save correction" if amt is not None else "Add report"}</button></form>'''


def _draft_form(draft=None):
    cid = escape(draft["campaign_id"]) if draft else ""
    name = escape(draft["name"]) if draft else ""
    notes = escape(draft["notes"]) if draft else ""
    budget = draft["budget_paise"] if draft else 0
    options = "".join(f'<option value="{k}"{" selected" if draft and draft["channel"]==k else ""}>{v}</option>'
                      for k, v in CHANNELS.items())
    return f'''<form method="post" action="/ads">
        <input type="hidden" name="action" value="draft">
        <label>Campaign ID <input name="campaign_id" value="{cid}" maxlength="60" required {"readonly" if draft else ""}></label>
        <label>Campaign name <input name="name" value="{name}" maxlength="80" required></label>
        <label>Lead channel <select name="channel">{options}</select></label>
        <label>Proposed daily amount (₹) <input name="budget" value="{budget//100}.{budget%100:02d}" maxlength="10" inputmode="decimal" required></label>
        <label>Creative notes <textarea name="notes" maxlength="500" rows="3">{notes}</textarea></label>
        <button>Save local draft</button></form>'''


def render(db):
    due = db.execute("""SELECT count(*) FROM leads WHERE source='meta'
        AND trim(campaign_id)<>'' AND permission='allowed' AND status NOT IN ('closed','enrolled')
        AND followup<>'' AND followup<=? AND received_on<=?""", (_today(), _today())).fetchone()[0]
    parts = [f'''<p class="eyebrow">ACQUISITION / OFFLINE</p><h1>Meta Ads</h1>
        <p class="intro">Compare reported spend with your {_rupees(BASELINE_PAISE)}/day reference across campaigns.
        This is a planning figure, not a spending limit or a charge.</p>
        <section><h2>Campaign results</h2>
        <p>Only Meta leads with a campaign ID count. Enrollments and verified fees follow the lead’s original date, even when payment comes later.</p>
        <a href="/leads">Campaign follow-ups due: {due}</a>''']
    for day, group in groupby(snapshot(db), key=lambda r: r["day"]):
        rows = list(group)
        if any(r["spend_paise"] is None for r in rows):
            summary = "Missing spend report · comparison unavailable"
        else:
            total = sum(r["spend_paise"] for r in rows)
            diff = total - BASELINE_PAISE
            variance = "on baseline" if not diff else f'{_rupees(abs(diff))} {"over" if diff>0 else "under"} baseline'
            summary = f"{_rupees(total)} reported · {variance}"
        parts.append(f'''<h3>{escape(day)} · {summary}</h3>
            <div class="table-scroll"><table><thead><tr><th>Campaign</th><th>Spend</th>
            <th>Leads</th><th>Qualified</th><th>Students</th><th>Enrollments</th>
            <th>Verified fees</th><th>Cost / lead</th><th>Cost / qualified</th>
            <th>Cost / student</th></tr></thead><tbody>''')
        for r in rows:
            actual = r["spend_paise"]
            label = "Edit" if actual is not None else "Add"
            stamp = f'<br><small>{escape(r["updated_at"])} UTC</small>' if r["updated_at"] else ""
            parts.append(f'''<tr><th scope="row">{escape(r["campaign_id"])}</th>
                <td>{_rupees(actual)}<details><summary>{label}</summary>{_spend_form(r)}{stamp}</details></td>
                <td>{r["lead_count"]}</td><td>{r["qualified_count"]}</td>
                <td>{r["student_count"]}</td><td>{r["enrollment_count"]}</td>
                <td>{_rupees(r["verified_fee_paise"])}</td><td>{_rupees(r["cost_per_lead_paise"])}</td>
                <td>{_rupees(r["cost_per_qualified_paise"])}</td><td>{_rupees(r["cost_per_student_paise"])}</td></tr>''')
        parts.append("</tbody></table></div>")
    parts.append(f'''<p><small>Qualified includes enrolled leads. Students count once per campaign and day.
        N/A means missing spend or nobody to divide by. Only recorded campaigns and days are shown.</small></p>
        </section><section><h2>Record a daily report</h2>
        <p>One fictional amount per campaign and day. Use Edit above to correct a report. Keep bank payments separate.</p>
        {_spend_form()}</section>
        <section><h2>Campaign drafts</h2><p>A draft changes neither spend reports nor live settings.
        Reusing a campaign ID updates that draft.</p>''')
    for draft in db.execute("SELECT * FROM ad_drafts ORDER BY campaign_id"):
        parts.append(f'''<details><summary>{escape(draft["name"])} · {escape(draft["campaign_id"])}
            · {_rupees(draft["budget_paise"])}/day · Draft</summary>{_draft_form(draft)}</details>''')
    parts.append(f'''<details><summary>New campaign draft</summary>{_draft_form()}</details></section>''')
    return "".join(parts)
