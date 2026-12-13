"""Owner-only fictional INR ledger. No OCR, bank connection or payment execution."""
import re
import secrets
import sqlite3
from datetime import datetime, timedelta, timezone
from html import escape as esc

IST = timezone(timedelta(hours=5, minutes=30))
ACCOUNTS = ("Main", "Secondary")
MAX_PAISE = 99_999_999_999


def _now():
    return datetime.now(IST).replace(tzinfo=None, second=0, microsecond=0)


def _has_leads(db):
    return bool(db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='leads'").fetchone())


def init(db):
    """Run after leads.init. Standalone tests can also run without a leads table."""
    linked = _has_leads(db)
    fk = "REFERENCES leads(id)" if linked else ""
    db.execute("CREATE TABLE IF NOT EXISTS students (id INTEGER PRIMARY KEY, name TEXT NOT NULL)")
    db.execute(f"""CREATE TABLE IF NOT EXISTS enrollments (
        id INTEGER PRIMARY KEY, student_id INTEGER NOT NULL REFERENCES students(id),
        lead_id INTEGER {fk}, student_name TEXT NOT NULL, course TEXT NOT NULL COLLATE NOCASE,
        fee_paise INTEGER NOT NULL CHECK(typeof(fee_paise)='integer' AND fee_paise BETWEEN 1 AND {MAX_PAISE}),
        enrolled_on TEXT NOT NULL, request_id TEXT UNIQUE,
        UNIQUE(student_id, course), UNIQUE(lead_id, course))""")
    db.execute(f"""CREATE TABLE IF NOT EXISTS receipts (
        id INTEGER PRIMARY KEY, enrollment_id INTEGER NOT NULL REFERENCES enrollments(id),
        amount_paise INTEGER NOT NULL CHECK(typeof(amount_paise)='integer' AND amount_paise BETWEEN 1 AND {MAX_PAISE}),
        reference TEXT NOT NULL, ref_key TEXT NOT NULL, account TEXT NOT NULL,
        paid_at TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN ('pending','verified','rejected')),
        bank_at TEXT, verified_at TEXT,
        CHECK((status='verified' AND verified_at IS NOT NULL AND bank_at IS NOT NULL)
           OR (status!='verified' AND verified_at IS NULL AND bank_at IS NULL)))""")
    # A rejected draft can be re-entered correctly. Neither a new student nor
    # another spelling of an active reference can cause a second posting.
    db.execute("""CREATE UNIQUE INDEX IF NOT EXISTS active_credit_ref ON receipts(ref_key)
                  WHERE status!='rejected'""")
    db.execute("""CREATE INDEX IF NOT EXISTS by_enrollment ON receipts(enrollment_id, status)""")
    db.execute(f"""CREATE TABLE IF NOT EXISTS expenses (
        id INTEGER PRIMARY KEY, payee TEXT NOT NULL, category TEXT NOT NULL,
        amount_paise INTEGER NOT NULL CHECK(typeof(amount_paise)='integer' AND amount_paise BETWEEN 1 AND {MAX_PAISE}),
        paid_on TEXT NOT NULL, account TEXT NOT NULL, reference TEXT NOT NULL,
        ref_key TEXT NOT NULL UNIQUE, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)""")
    if not db.execute("SELECT 1 FROM enrollments LIMIT 1").fetchone():
        lead = db.execute("SELECT id,name,course FROM leads WHERE id=1").fetchone() if linked else None
        name = lead["name"] if lead else "Learner 01"
        course = (lead["course"] if lead else "") or "Course A"
        db.execute("INSERT INTO students(id,name) VALUES(1,?)", (name,))
        db.execute("""INSERT INTO enrollments(id,student_id,lead_id,student_name,course,fee_paise,enrolled_on)
                      VALUES(1,1,?,?,?,1200000,?)""",
                   (lead["id"] if lead else None, name, course, _now().date().isoformat()))


# Incoming money is counted from one source only: independently matched credits.
_BALANCES = """SELECT e.id, e.lead_id, e.student_id, e.student_name, e.course,
                      e.enrolled_on, e.fee_paise, COALESCE(SUM(r.amount_paise),0) AS paid_paise
               FROM enrollments e LEFT JOIN receipts r
               ON e.id=r.enrollment_id AND r.status='verified'"""


def _balance(row):
    result = dict(row)
    net = result["fee_paise"] - result["paid_paise"]
    result.update(due_paise=max(net, 0), credit_paise=max(-net, 0))
    return result


def snapshot(db):
    return [_balance(r) for r in db.execute(_BALANCES + " GROUP BY e.id ORDER BY e.id")]


def balance(db, enrollment_id):
    row = db.execute(_BALANCES + " WHERE e.id=? GROUP BY e.id", (enrollment_id,)).fetchone()
    return _balance(row) if row else None


def verified_receipts(db):
    return [dict(r) for r in db.execute("""SELECT id, enrollment_id, amount_paise, substr(bank_at,1,10) AS paid_on
                                           FROM receipts WHERE status='verified' ORDER BY id""")]


def _money(paise):
    whole, cents = divmod(paise, 100)
    return f"₹{whole:,}" + (f".{cents:02}" if cents else "")


def _amount(raw):
    # No float conversion, silent sub-paise rounding, exponents or signs.
    s = raw.strip().removeprefix("₹").strip()
    if not re.fullmatch(r"(?:[0-9]{1,9}|[0-9]{1,3}(?:,[0-9]{3}){1,2}|[0-9]{1,2}(?:,[0-9]{2}){1,2},[0-9]{3})(?:[.][0-9]{1,2})?", s):
        raise ValueError("Enter a positive rupee amount with at most two decimal places.")
    whole, _, fraction = s.replace(",", "").partition(".")
    paise = int(whole) * 100 + int(fraction.ljust(2, "0"))
    if not 0 < paise <= MAX_PAISE:
        raise ValueError("The amount is outside this demo’s positive rupee range.")
    return paise


def _text(form, field, max_len=80):
    value = form.get(field, "").strip()
    if not value or not value.isprintable() or len(value) > max_len:
        raise ValueError(f"Enter a valid {field.replace('_',' ')} (up to {max_len} characters).")
    if field in {"student_name", "course", "payee", "category"} and (
            value[0] in "=+-@" or "@" in value or re.search(r"[0-9]{7}", value)):
        raise ValueError("Use short fictional labels, not contact details or formulas.")
    return " ".join(value.split())


def _id(form, field):
    value = form.get(field, "")
    if not re.fullmatch(r"[1-9][0-9]{0,17}", value):
        raise ValueError(f"Choose a valid {field.replace('_id','')}.")
    return int(value)


def _ref(form, field):
    value = _text(form, field, 50)
    if not re.fullmatch(r"[A-Za-z0-9 -]+", value):
        raise ValueError("Use letters, digits, spaces or hyphens in the demo bank reference.")
    key = re.sub(r"[ -]", "", value).upper()
    if len(key) < 4:
        raise ValueError("Use at least four letters or digits in the demo bank reference.")
    if key.isdigit() and len(key) >= 15:
        raise ValueError("Use a short fictional reference, not a card or account number.")
    return value, key


def _account(form, field="account"):
    value = form.get(field)
    if value not in ACCOUNTS:
        raise ValueError("Choose a known fictional account. Never enter banking details.")
    return value


def _date(form, field, day=False):
    raw = form.get(field, "")
    pattern = "%Y-%m-%d" if day else "%Y-%m-%dT%H:%M"
    try:
        dt = datetime.strptime(raw, pattern)
    except ValueError:
        raise ValueError("Enter a valid date and time in IST.") from None
    if dt.strftime(pattern) != raw or dt > _now():
        raise ValueError("Use a valid date or time no later than now, in IST.")
    return raw


def _enroll(db, f):
    course, fee = _text(f, "course"), _amount(f.get("fee", ""))
    lead_id = _id(f, "lead_id") if f.get("lead_id") else None
    student_id = _id(f, "student_id") if f.get("student_id") else None
    request_id = _text(f, "request_id", 64) if f.get("request_id") else None
    if request_id and db.execute("SELECT 1 FROM enrollments WHERE request_id=?", (request_id,)).fetchone():
        return "This enrollment form has already been submitted."
    lead = None
    if lead_id:
        if _has_leads(db):
            lead = db.execute("SELECT name FROM leads WHERE id=?", (lead_id,)).fetchone()
        if not lead:
            raise ValueError("That lead does not exist.")
        existing = db.execute("SELECT student_id FROM enrollments WHERE lead_id=?", (lead_id,)).fetchone()
        if existing:
            if student_id and student_id != existing["student_id"]:
                raise ValueError("This lead already belongs to another student.")
            student_id = existing["student_id"]
    if student_id:
        student = db.execute("SELECT name FROM students WHERE id=?", (student_id,)).fetchone()
        if not student:
            raise ValueError("That student does not exist.")
        name = student["name"]
        if f.get("student_name", "").strip() and _text(f, "student_name") != name:
            raise ValueError("Use the existing student’s name or leave the new name blank.")
        if db.execute("SELECT 1 FROM enrollments WHERE student_id=? AND course=?", (student_id, course)).fetchone():
            return "That student is already enrolled on this course."
    else:
        name = lead["name"] if lead and not f.get("student_name", "").strip() else _text(f, "student_name")
        student_id = db.execute("INSERT INTO students(name) VALUES(?)", (name,)).lastrowid
    eid = db.execute("""INSERT INTO enrollments(student_id,lead_id,student_name,course,fee_paise,enrolled_on,request_id)
                        VALUES(?,?,?,?,?,?,?)""",
                     (student_id, lead_id, name, course, fee, _now().date().isoformat(), request_id)).lastrowid
    if lead_id:
        db.execute("UPDATE leads SET status='enrolled', followup='' WHERE id=?", (lead_id,))
        if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='lead_events'").fetchone():
            db.execute("INSERT INTO lead_events(lead_id,kind) VALUES(?, 'enrolled')", (lead_id,))
    return f"Enrollment #{eid} added. Agreed fee: {_money(fee)}."


def _receipt(db, f):
    eid = _id(f, "enrollment_id")
    if not balance(db, eid):
        raise ValueError("That enrollment does not exist.")
    amount = _amount(f.get("amount", ""))
    ref, key = _ref(f, "reference")
    paid_at, account = _date(f, "paid_at"), _account(f)
    try:
        rid = db.execute("""INSERT INTO receipts(enrollment_id,amount_paise,reference,ref_key,paid_at,account)
                            VALUES(?,?,?,?,?,?)""", (eid, amount, ref, key, paid_at, account)).lastrowid
    except sqlite3.IntegrityError:
        if db.execute("SELECT 1 FROM receipts WHERE ref_key=? AND status!='rejected'", (key,)).fetchone():
            return "Duplicate bank reference. No new receipt or credit was recorded."
        raise
    return f"Receipt #{rid} is pending. No credit until you match it independently."


def _verify(db, f):
    rid = _id(f, "receipt_id")
    row = db.execute("SELECT * FROM receipts WHERE id=?", (rid,)).fetchone()
    if not row:
        raise ValueError("That receipt does not exist.")
    if row["status"] != "pending":
        return "This receipt was already reviewed. No balance changed."
    if f.get("confirmed") != "yes":
        raise ValueError("Confirm an independent bank credit, not a screenshot.")
    _, key = _ref(f, "bank_reference")
    if (key != row["ref_key"] or _account(f, "bank_account") != row["account"]
            or _amount(f.get("bank_amount", "")) != row["amount_paise"]):
        raise ValueError("The bank amount, reference or account differs. Receipt still pending.")
    bank_at = _date(f, "bank_at")
    if bank_at < row["paid_at"]:
        raise ValueError("Bank posting precedes the claimed payment. Check both times.")
    count = db.execute("""UPDATE receipts SET status='verified',bank_at=?,verified_at=CURRENT_TIMESTAMP
                          WHERE id=? AND status='pending'""", (bank_at, rid)).rowcount
    if not count:
        return "This receipt was already reviewed. No balance changed."
    totals = balance(db, row["enrollment_id"])
    return f"Receipt #{rid} verified. {_money(totals['paid_paise'])} paid, {_money(totals['due_paise'])} due."


def _expense(db, f):
    ref, key = _ref(f, "reference")
    amount = _amount(f.get("amount", ""))
    values = (_text(f, "payee"), _text(f, "category"), amount, _date(f, "paid_on", day=True),
              _account(f), ref, key)
    count = db.execute("""INSERT INTO expenses(payee,category,amount_paise,paid_on,account,reference,ref_key)
                          VALUES(?,?,?,?,?,?,?) ON CONFLICT(ref_key) DO NOTHING""", values).rowcount
    if not count:
        return "Duplicate outgoing reference. No new expense was recorded."
    return f"Recorded {_money(amount)} outgoing. Student balances are unchanged."


def post(db, form):
    action = form.get("action")
    if action == "reject":
        count = db.execute("UPDATE receipts SET status='rejected' WHERE id=? AND status='pending'",
                           (_id(form, "receipt_id"),)).rowcount
        return "Draft rejected. No credit posted." if count else "No pending draft found."
    handler = {"enroll": _enroll, "receipt": _receipt, "verify": _verify, "expense": _expense}.get(action)
    if not handler:
        raise ValueError("Unknown ledger action.")
    return handler(db, form)


def _account_picker(field="account", label="Receiving account"):
    options = "".join(f"<option>{esc(a)}</option>" for a in ACCOUNTS)
    return f'<label>{label}<select name="{field}" required><option value="">Choose alias</option>{options}</select></label>'


def _review(r):
    rid = r["id"]
    return f"""<fieldset><legend>Receipt #{rid} · Unverified</legend>
      <p><b>{esc(r['student_name'])} · {esc(r['course'])}</b> (enrollment #{r['enrollment_id']})<br>
      Claimed: {_money(r['amount_paise'])} · {esc(r['reference'])} · {esc(r['account'])} ·
      {esc(r['paid_at'].replace('T',' '))} IST</p>
      <p>Simulate a separate bank check. Type the matching credit details below. A screenshot alone is not proof.</p>
      <form method="post" action="/ledger"><input type="hidden" name="action" value="verify">
      <input type="hidden" name="receipt_id" value="{rid}">
      <label>Credited ₹<input name="bank_amount" required inputmode="decimal" maxlength="16"></label>
      <label>Bank reference<input name="bank_reference" required maxlength="50"></label>
      {_account_picker('bank_account','Credited account')}
      <label>Bank posting (IST)<input type="datetime-local" name="bank_at" required></label>
      <p><label><input type="checkbox" name="confirmed" value="yes" required>
      I checked a separate fictional bank record.</label></p><button>Verify and post credit</button></form>
      <form method="post" action="/ledger"><input type="hidden" name="action" value="reject">
      <input type="hidden" name="receipt_id" value="{rid}"><p><button>Reject unverified draft</button></p></form></fieldset>"""


def render(db):
    rows = snapshot(db)
    now = _now().isoformat(timespec="minutes")
    expenses = db.execute("SELECT * FROM expenses ORDER BY paid_on DESC,id DESC").fetchall()
    receipts = db.execute("""SELECT r.*,e.student_name,e.course FROM receipts r
                             JOIN enrollments e ON e.id=r.enrollment_id ORDER BY r.id DESC""").fetchall()
    pending = [r for r in receipts if r["status"] == "pending"]
    total = sum(e["paid_paise"] for e in rows)
    due = sum(e["due_paise"] for e in rows)
    paid_out = sum(x["amount_paise"] for x in expenses)
    seats = "".join(f"""<tr id="enrollment-{r['id']}"><td>#{r['id']}</td>
        <td>{esc(r['student_name'])} · S{r['student_id']}</td><td>{esc(r['course'])}</td>
        <td>{_money(r['fee_paise'])}</td><td>{_money(r['paid_paise'])}</td>
        <td><b>{_money(r['due_paise'])}</b></td><td>{_money(r['credit_paise'])}</td></tr>""" for r in rows)
    options = "".join(f'<option value="{r["id"]}">#{r["id"]} · {esc(r["student_name"])} · {esc(r["course"])}</option>' for r in rows)
    students = "".join(f'<option value="{s["id"]}">S{s["id"]} · {esc(s["name"])}</option>'
                       for s in db.execute("SELECT id,name FROM students ORDER BY id"))
    leads = ""
    if _has_leads(db):
        leads = "".join(f'<option value="{l["id"]}">#{l["id"]} · {esc(l["name"])} · {esc(l["course"] or "")}</option>'
                        for l in db.execute("SELECT id,name,course FROM leads ORDER BY id DESC"))
    queue = "".join(_review(r) for r in pending) or "<p>No receipts waiting for a match.</p>"
    history = "".join(f"""<tr id="receipt-{r['id']}"><td>#{r['id']} · {esc(r['status'])}</td>
        <td>#{r['enrollment_id']} · {esc(r['student_name'])}</td><td>{_money(r['amount_paise'])}</td>
        <td>{esc(r['reference'])} · {esc(r['account'])}</td><td>{esc(r['paid_at'].replace('T',' '))}</td>
        <td>{esc((r['bank_at'] or '—').replace('T',' '))}</td></tr>""" for r in receipts)
    outgoing = "".join(f"""<tr id="expense-{x['id']}"><td>{esc(x['paid_on'])}</td><td>{esc(x['payee'])}</td>
        <td>{esc(x['category'])}</td><td>{esc(x['reference'])} · {esc(x['account'])}</td>
        <td>{_money(x['amount_paise'])}</td></tr>""" for x in expenses)
    return f"""<h1>Students &amp; fees</h1>
    <p class="intro">{len(set(e['student_id'] for e in rows))} distinct students · {len(rows)} enrollments ·
      <a href="#review">{len(pending)} pending receipts</a></p>
    <div class="cards"><a href="#history"><strong>{_money(total)}</strong><span>Verified payments</span></a>
      <a href="#balances"><strong>{_money(due)}</strong><span>Fees due</span></a>
      <a href="#expenses"><strong>{_money(paid_out)}</strong><span>Paid out</span></a></div>
    <section id="balances"><h2>Course balances</h2><div class="table-scroll">
      <table><thead><tr><th>Enrollment</th><th>Student</th><th>Course</th><th>Fee</th><th>Paid</th><th>Due</th><th>Credit</th></tr></thead>
      <tbody>{seats}</tbody></table></div>
      <details><summary>Add enrollment</summary>
      <p>Choose a lead to link the campaign and reuse its name, or enter a fictional name.
      Choose an existing student for another course. Matching names alone are not merged.</p>
      <form method="post" action="/ledger"><input type="hidden" name="action" value="enroll">
        <input type="hidden" name="request_id" value="{secrets.token_hex(16)}">
        <label>Source lead<select name="lead_id"><option value="">No lead</option>{leads}</select></label>
        <label>Student<select name="student_id"><option value="">New or linked student</option>{students}</select></label>
        <label>New student name<input name="student_name" maxlength="80"></label>
        <label>Course<input name="course" required maxlength="80"></label>
        <label>Agreed fee ₹<input name="fee" required inputmode="decimal" maxlength="16"></label>
        <button>Add enrollment</button></form></details></section>
    <section id="review"><h2>Receipt review</h2>{queue}</section>
    <section><h2>Stage a receipt</h2><p><a href="/scan">Scan a fictional receipt</a> or enter it here. Use the bank transaction reference, not a screenshot filename.</p>
      <form method="post" action="/ledger"><input type="hidden" name="action" value="receipt">
        <label>Enrollment<select name="enrollment_id" required>{options}</select></label>
        <label>Amount ₹<input name="amount" placeholder="5000" required inputmode="decimal" maxlength="16"></label>
        <label>Reference<input name="reference" placeholder="DEMO-001" required maxlength="50"></label>
        <label>Payment time (IST)<input type="datetime-local" name="paid_at" required value="{now}"></label>
        {_account_picker()}<button>Stage receipt</button></form></section>
    <section id="history"><h2>Receipt history</h2><div class="table-scroll">
      <table><thead><tr><th>Receipt</th><th>Enrollment</th><th>Amount</th><th>Reference · account</th><th>Claimed (IST)</th><th>Posted (IST)</th></tr></thead>
      <tbody>{history or '<tr><td colspan="6">No receipts yet.</td></tr>'}</tbody></table></div></section>
    <section id="expenses"><h2>Outgoing expenses</h2><p>Log a past expense only. Do not enter a refund or transfer between your own accounts.</p>
      <form method="post" action="/ledger"><input type="hidden" name="action" value="expense">
        <label>Paid to<input name="payee" required maxlength="80"></label>
        <label>Category<input name="category" required maxlength="80"></label>
        <label>Amount ₹<input name="amount" required inputmode="decimal" maxlength="16"></label>
        <label>Paid on (IST)<input name="paid_on" type="date" required value="{now[:10]}" max="{now[:10]}"></label>
        {_account_picker('account','Paying account')}
        <label>Reference<input name="reference" required maxlength="50"></label>
        <button>Record expense</button></form>
      <div class="table-scroll"><table><thead><tr><th>Date</th><th>Payee</th><th>Category</th><th>Reference · account</th><th>Paid</th></tr></thead>
      <tbody>{outgoing or '<tr><td colspan="5">No outgoing expenses yet.</td></tr>'}</tbody></table></div></section>"""
