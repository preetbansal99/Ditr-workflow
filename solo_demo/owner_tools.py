"""Owner-session demo tools. No external calls, SQL from clients, or write tools.

app.py authenticates the owner and checks CSRF before calling this module.
The business data export is a *separate* owner download, never an MCP tool.
"""
from datetime import date, datetime, timedelta, timezone
from hashlib import sha256
from html import escape
import json
import re
import sqlite3

if __package__:
    from . import ads, ledger
else:
    import ads, ledger

IST = timezone(timedelta(hours=5, minutes=30))
MAX_ID = 2**53 - 1  # round trips exactly through JSON clients


def init(db):
    """No extra tables, credentials, or cached balances."""


def _today():
    return datetime.now(IST).date().isoformat()


def _validated_date(day):
    if not isinstance(day, str) or len(day) != 10 or date.fromisoformat(day).isoformat() != day:
        raise ValueError
    return day


def _money(paise):
    whole, fraction = divmod(paise, 100)
    return f"₹{whole:,}" + (f".{fraction:02}" if fraction else "")


def _balance(db, enrollment_id):
    if type(enrollment_id) is not int or not 1 <= enrollment_id <= MAX_ID:
        raise ValueError
    data = ledger.balance(db, enrollment_id)
    if data is None:
        return None, "No matching enrollment. Check the number in Students & fees."
    fields = {k: data[k] for k in ("fee_paise", "paid_paise", "due_paise", "credit_paise")}
    fields.update(enrollment_id=enrollment_id, currency="INR", source=f"/ledger#enrollment-{enrollment_id}")
    text = (f"Enrollment #{enrollment_id}: {_money(data['fee_paise'])} agreed, "
            f"{_money(data['paid_paise'])} verified, {_money(data['due_paise'])} due, "
            f"{_money(data['credit_paise'])} credit.")
    return fields, text


def _counts(db, **args):
    sql = "SELECT count(DISTINCT student_id), count(*), count(DISTINCT course) FROM enrollments"
    values = ()
    if "course" in args:
        course = args["course"]
        if (not isinstance(course, str) or not course.strip() or len(course) > 100
                or not course.isprintable()):
            raise ValueError
        sql += " WHERE course=?"
        values = (course.strip(),)
    students, seats, courses = db.execute(sql, values).fetchone()
    data = dict(student_count=students, enrollment_count=seats, course_count=courses, source="/ledger")
    return data, f"Distinct students: {students}. Enrollments: {seats}. Courses: {courses}."


def _expenses(db):
    n, total = db.execute("SELECT count(*), coalesce(sum(amount_paise), 0) FROM expenses").fetchone()
    data = dict(expense_count=n, total_paise=total, currency="INR", source="/ledger")
    return data, f"Expenses recorded: {n}, totalling {_money(total)}. Ad reports are separate."


def _followups(db, **args):
    day = _validated_date(args.get("as_of", _today()))
    due, late = db.execute("""SELECT count(*), count(CASE WHEN followup < ? THEN 1 END)
        FROM leads WHERE followup != '' AND followup <= ? AND permission='allowed'
        AND status NOT IN ('enrolled','closed')""", (day, day)).fetchone()
    data = dict(as_of=day, due_count=due, overdue_count=late, source="/leads")
    return data, f"Follow-ups due by {day} (IST): {due}, including {late} overdue. Only permitted contacts."


def _ad_day(db, **args):
    day = _validated_date(args.get("day", _today()))
    if day > _today():
        raise ValueError
    # Same cohorts as /ads; not a sum of cash receipts received on this day.
    rows = [r for r in ads.snapshot(db) if r["day"] == day]
    reports = [r["spend_paise"] for r in rows if r["spend_paise"] is not None]
    total = sum(reports) if reports else None
    leads = sum(r["lead_count"] for r in rows)
    fees = sum(r["verified_fee_paise"] for r in rows)
    missing = sum(r["lead_count"] for r in rows if r["spend_paise"] is None)
    unattributed = db.execute("""SELECT count(*) FROM leads WHERE source='meta'
                                  AND received_on=? AND trim(campaign_id)=''""", (day,)).fetchone()[0]
    data = dict(day=day, report_count=len(reports), reported_spend_paise=total, lead_count=leads,
                leads_without_report=missing, unattributed_lead_count=unattributed,
                verified_fee_paise=fees, currency="INR", source="/ads")
    amount = "no spend reported" if total is None else f"{_money(total)} reported"
    return data, (f"Meta on {day} (IST): {amount}, {leads} campaign leads ({missing} without a spend report), "
                  f"{_money(fees)} in verified fees from those leads to date. "
                  f"Other leads without a campaign: {unattributed}. Local records only.")


def _tool(name, description, handler, properties, required=()):
    return (handler, {"name": name, "description": description,
                      "inputSchema": {"type": "object", "properties": properties,
                                      "required": list(required), "additionalProperties": False},
                      "annotations": {"readOnlyHint": True, "openWorldHint": False}})


_DAY = {"type": "string", "format": "date", "description": "YYYY-MM-DD. Defaults to today in India."}
_TOOLS = dict((spec["name"], (fn, spec)) for fn, spec in (
    _tool("enrollment_balance", "Agreed fee, verified credits, due and excess in INR paise for one enrollment.",
          _balance, {"enrollment_id": {"type": "integer", "minimum": 1, "maximum": MAX_ID}}, ("enrollment_id",)),
    _tool("course_counts", "Count distinct students, enrollments and courses, optionally for one course.",
          _counts, {"course": {"type": "string", "minLength": 1, "maxLength": 100}}),
    _tool("expense_summary", "Total of all recorded outgoing expenses in INR paise, not ad reports.", _expenses, {}),
    _tool("followups_due", "Count due and overdue follow-ups for open leads with permission.", _followups, {"as_of": _DAY}),
    _tool("meta_day", "Local Meta leads and reported spend in INR paise by day; missing spend is null.",
          _ad_day, {"day": _DAY}),
))


def dispatch(db, request):
    """Small stateless JSON-RPC subset for an authenticated local owner only."""
    req_id = request.get("id") if isinstance(request, dict) else None
    if not (type(req_id) is int or (isinstance(req_id, str) and len(req_id) <= 128
                                   and req_id.isprintable())):
        req_id = None
    response = {"jsonrpc": "2.0", "id": req_id}

    def error(code, message):
        return dict(response, error={"code": code, "message": message})

    if req_id is None or request.get("jsonrpc") != "2.0" or not isinstance(request.get("method"), str):
        return error(-32600, "Expected a JSON-RPC 2.0 request with an ID.")
    method = request["method"]
    if method not in {"server/discover", "tools/list", "tools/call"}:
        return error(-32601, "Method not found.")
    params = request.get("params", {})
    if not isinstance(params, dict) or not isinstance(params.get("_meta", {}), dict):
        return error(-32602, "Expected an object for params.")
    if method != "tools/call":
        if params.keys() - {"_meta"}:
            return error(-32602, "Unexpected parameters.")
        if method == "server/discover":
            return dict(response, result={"supportedVersions": ["2026-07-28"], "capabilities": {"tools": {}}})
        return dict(response, result={"tools": [spec for _, spec in _TOOLS.values()]})

    name, args = params.get("name"), params.get("arguments", {})
    if not isinstance(name, str) or name not in _TOOLS:
        return error(-32602, "Unknown read tool.")
    run, spec = _TOOLS[name]
    schema = spec["inputSchema"]
    if (params.keys() - {"name", "arguments", "_meta"} or not isinstance(args, dict)
            or args.keys() - schema["properties"].keys() or set(schema["required"]) - args.keys()):
        return error(-32602, "Invalid tool arguments.")
    try:
        data, text = run(db, **args)
    except ValueError:
        return error(-32602, "Check the enrollment number, course or date.")
    except sqlite3.Error:
        return error(-32603, "The local records could not be read.")
    result = {"content": [{"type": "text", "text": text}], "isError": data is None}
    if data is not None:
        result["structuredContent"] = data
        result["content"][0]["text"] += " Source: " + data["source"]
    return dict(response, result=result)


def _request(name, arguments):
    return {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
            "params": {"name": name, "arguments": arguments}}


def post(db, form):
    """Use the same read dispatcher as /mcp. The app escapes this plain flash."""
    name = form.get("tool")
    if name not in _TOOLS:
        raise ValueError("Choose a read tool.")
    args = {k: form[k] for k in _TOOLS[name][1]["inputSchema"]["properties"] if form.get(k)}
    if "enrollment_id" in args:
        if not re.fullmatch(r"[1-9][0-9]{0,15}", args["enrollment_id"]):
            raise ValueError("Use a positive enrollment number.")
        args["enrollment_id"] = int(args["enrollment_id"])
    response = dispatch(db, _request(name, args))
    if "error" in response:
        raise ValueError(response["error"]["message"])
    return response["result"]["content"][0]["text"]


def render(db):
    today = _today()
    example = escape(json.dumps(_request("enrollment_balance", {"enrollment_id": 1}), indent=2))
    return f"""<p class="eyebrow">READ ONLY</p><h1>ChatGPT tools</h1>
    <p class="intro">Try the lookups locally. No plugin is connected and no data leaves this demo.</p>
    <section><h2>Check one enrollment</h2>
      <form method="post" action="/tools"><label>Enrollment number
        <input required type="number" min="1" step="1" name="enrollment_id" value="1"></label>
        <button name="tool" value="enrollment_balance">Check balance</button></form>
      <p>Only independently verified receipts count toward the balance. <a href="/ledger">View ledger</a></p>
    </section>
    <section><h2>Ask about the business</h2>
      <form method="post" action="/tools"><label>Course (optional)
        <input name="course" maxlength="100" placeholder="All courses"></label>
        <button name="tool" value="course_counts">Count students</button></form>
      <form method="post" action="/tools"><label>Due by (IST)
        <input type="date" name="as_of" value="{today}" required></label>
        <button name="tool" value="followups_due">Count follow-ups</button></form>
      <form method="post" action="/tools"><label>Report day (IST)
        <input type="date" name="day" value="{today}" max="{today}" required></label>
        <button name="tool" value="meta_day">Check Meta spend</button></form>
      <form method="post" action="/tools"><button name="tool" value="expense_summary">Total expenses</button></form>
      <p>Compare with <a href="/leads">Leads</a>, <a href="/ledger">Students &amp; fees</a> or <a href="/ads">Meta Ads</a>.</p>
    </section>
    <section><h2>Owner backup</h2>
      <p>The <a href="/backup">JSON backup</a> contains private fictional records. It is not encrypted.
      Keep the file private. Temporary previews, the reply scratchpad, sessions and images are excluded.</p>
      <details><summary>Local tool request example</summary>
      <p>POST /mcp uses an owner session and CSRF token. The backup is not a tool.</p>
      <pre>{example}</pre></details></section>"""


# V1 is a projection, never a database dump. Fixed table and column names in
# FK order; a future session, file, OCR, message or secret field cannot leak.
BACKUP_COLUMNS = {
    "leads": "id name course status permission source followup external_id campaign_id received_on",
    "lead_events": "id lead_id kind created_at",
    "lead_imports": "batch_id digest receipt created_at",
    "students": "id name",
    "enrollments": "id student_id lead_id student_name course fee_paise enrolled_on request_id",
    "receipts": "id enrollment_id amount_paise reference ref_key account paid_at created_at status bank_at verified_at",
    "expenses": "id payee category amount_paise paid_on account reference ref_key created_at",
    "ad_spend": "campaign_id day spend_paise updated_at",
    "ad_drafts": "campaign_id name budget_paise channel notes updated_at",
}


def digest(tables):
    """Detect accidental changes, not malicious changes or proof of bank credits."""
    normalized = json.dumps(tables, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return sha256(normalized.encode()).hexdigest()


def export_snapshot(db):
    # Keep the projections consistent even if another client is posting a receipt.
    # Use a nested read transaction to avoid committing work owned by the caller.
    db.execute("SAVEPOINT ditr_export")
    tables = {}
    try:
        for table, fields in BACKUP_COLUMNS.items():
            columns = ", ".join(fields.split())
            rows = db.execute(f"SELECT {columns} FROM {table} ORDER BY rowid")
            tables[table] = [dict(row) for row in rows]
        stamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
    finally:
        db.execute("RELEASE ditr_export")
    return {"schema_version": 1, "created_at_utc": stamp, "tables": tables,
            "tables_sha256": digest(tables)}
