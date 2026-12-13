"""Loopback-only DITR demo. Do not expose it or use it for live records."""
import argparse
import hmac
import json
import os
import re
import secrets
import sqlite3
import time
from contextlib import closing
from datetime import datetime, timedelta, timezone
from email import policy
from email.parser import BytesParser
from html import escape
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qsl, urlsplit

import ads, drafts, leads, ledger, owner_tools, scan

HERE = Path(__file__).resolve().parent
PAGES = {"/leads": ("Leads", leads), "/ledger": ("Students & fees", ledger),
         "/ads": ("Meta Ads", ads), "/drafts": ("Reply drafts", drafts),
         "/tools": ("ChatGPT tools", owner_tools)}
MAX_BODY = 256_000

def connect(path):
    db = sqlite3.connect(path, timeout=5)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys=ON")
    return db

def init(path):
    with closing(connect(path)) as db, db:
        for module in (leads, ledger, ads, drafts, owner_tools):
            module.init(db)

def dashboard(db):
    open_leads = db.execute("SELECT count(*) FROM leads WHERE status NOT IN ('enrolled','closed') AND permission!='opted_out'").fetchone()[0]
    due = db.execute("SELECT count(*) FROM leads WHERE followup != '' AND followup<=? AND permission='allowed' AND status NOT IN ('enrolled','closed')", (datetime.now(timezone(timedelta(hours=5,minutes=30))).date().isoformat(),)).fetchone()[0]
    students = db.execute("SELECT count(*) FROM enrollments").fetchone()[0]
    balances = ledger.snapshot(db)
    def rupees(paise):
        whole, fraction = divmod(paise,100)
        return f"₹{whole:,}" + (f".{fraction:02}" if fraction else "")
    due_fees = rupees(sum(x["due_paise"] for x in balances))
    verified = rupees(sum(x["paid_paise"] for x in balances))
    return f"""<p class="eyebrow">SOLO WORKSPACE</p><h1>DITR operations</h1><p class="intro">Track enquiries, enrollments and fee payments in one place.</p>
    <div class="cards"><a href="/leads"><strong>{open_leads}</strong><span>Open enquiries</span></a>
    <a href="/leads"><strong>{due}</strong><span>Follow-ups due</span></a>
    <a href="/ledger"><strong>{students}</strong><span>Enrollments</span></a>
    <a href="/ledger"><strong>{verified}</strong><span>Verified tuition receipts</span></a>
    <a href="/ledger"><strong>{due_fees}</strong><span>Fees outstanding</span></a></div>
    <section><h2>Try the workflow</h2><ol>
      <li>Review a fictional enquiry in <a href="/leads">Leads</a>.</li>
      <li>In <a href="/scan">Receipt scan</a> or <a href="/ledger">Students &amp; fees</a>, stage a ₹5,000 receipt for the ₹12,000 sample enrollment. Use fictional transaction details.</li>
      <li>Use the independent-verification control to simulate a bank match. Check that the balance is ₹7,000. Submitting the same transaction should never credit it twice.</li>
      <li>Compare the fee in <a href="/ads">Meta Ads</a> and <a href="/tools">ChatGPT tools</a>. No live integration is active.</li>
    </ol></section>"""

def frame(title, path, body, csrf=None, flash=None):
    nav = ""
    if csrf:
        primary = [("/", "Overview")] + [(href, v[0]) for href, v in PAGES.items()] + [("/scan", "Receipt scan")]
        nav = '<nav aria-label="Pages">' + ''.join(f'<a href="{href}"'+(' aria-current="page"' if href==path else '')+f'>{escape(label)}</a>' for href,label in primary) + '</nav>'
        body = re.sub(r'(<form\b[^>]*\bmethod\s*=\s*["\']?post["\']?[^>]*>)',
                      lambda m: m.group(1)+f'<input type="hidden" name="csrf" value="{csrf}">',body,flags=re.I)
    message = f'<p class="flash" role="status">{escape(str(flash))}</p>' if flash else ''
    token = f'<meta name="csrf-token" content="{csrf}">' if csrf else ''
    account = '<a href="/backup">Download backup</a><form method="post" action="/logout"><input type="hidden" name="csrf" value="'+csrf+'"><button type="submit">Sign out</button></form>' if csrf else ''
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">{token}
    <title>{escape(title)} | DITR</title><link rel="stylesheet" href="/style.css"><script src="/ui.js" defer></script></head><body>
    <header><div class="top"><a href="/" class="brand">DITR<span> / Operations</span></a><div class="account">{account}</div></div>{nav}</header>
    <main><p class="notice">Fictional data only. No live ads, payments, or messages.</p>{message}{body}</main></body></html>"""

class Portal(HTTPServer):
    allow_reuse_address = True
    def __init__(self, port, db_path, password):
        super().__init__(("127.0.0.1", port), Handler)
        self.db_path, self.password = db_path, password
        self.sessions = {}
        self.failures = []
    def mint(self):
        now = time.monotonic()
        self.sessions = {k:v for k,v in self.sessions.items() if v["expires"] > now}
        key = secrets.token_urlsafe(32)
        self.sessions[key] = {"csrf":secrets.token_hex(32),"expires":now+8*3600}
        return key

class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.0"
    def setup(self):
        self.request.settimeout(8)
        super().setup()

    def log_message(self, *args):
        pass

    def emit(self, status, body, kind="text/html; charset=utf-8", **headers):
        content = body.encode() if isinstance(body,str) else body
        self.send_response(int(status))
        self.send_header("Content-Type",kind)
        self.send_header("Content-Length",str(len(content)))
        self.send_header("Cache-Control","no-store")
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Referrer-Policy","no-referrer")
        self.send_header("Content-Security-Policy","default-src 'none'; style-src 'self'; script-src 'self'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'; img-src 'self' data:")
        for k,v in headers.items(): self.send_header(k.replace("_","-"),v)
        self.end_headers()
        self.wfile.write(content)

    def redirect(self, target, **headers):
        self.emit(303, "", Location=target, **headers)

    def resolve(self):
        host = self.headers.get("Host")
        p = self.server.server_port
        if host not in (f"127.0.0.1:{p}",f"localhost:{p}"):
            self.emit(400,"Invalid host")
            return None
        u = urlsplit(self.path)
        if u.netloc or u.scheme:
            self.emit(400,"Invalid path")
            return None
        return u.path

    def auth(self):
        try:
            jar = SimpleCookie(self.headers.get("Cookie",""))
            key = jar["ditr_demo"].value if "ditr_demo" in jar else None
            session = self.server.sessions.get(key)
            if session and session["expires"] <= time.monotonic(): session = None
            return key, session
        except (ValueError, KeyError):
            return None, None

    def login(self, flash=None):
        self.emit(200 if flash is None else 401,frame("Sign in","/login",'''<section class="login"><h1>Owner demo sign-in</h1><p>Use the password printed when you started this local demo.</p><form method="post" action="/login"><label>Password <input type="password" name="password" required maxlength="256" autocomplete="current-password"></label><button>Open workspace</button></form></section>''',flash=flash))

    def do_GET(self):
        path = self.resolve()
        if path is None: return
        if path in {"/style.css","/ui.js"}:
            kind = "text/css" if path == "/style.css" else "text/javascript"
            self.emit(200, (HERE/path.removeprefix("/")).read_bytes(), kind+"; charset=utf-8")
            return
        _, sess = self.auth()
        if path == "/login":
            return self.redirect("/") if sess else self.login()
        if not sess:
            return self.emit(401,"Sign in first") if path in {"/mcp","/backup"} else self.redirect("/login")
        try:
            with closing(connect(self.server.db_path)) as db:
                if path == "/backup":
                    payload = json.dumps(owner_tools.export_snapshot(db),ensure_ascii=False,indent=2)
                    return self.emit(200,payload,"application/json; charset=utf-8", Content_Disposition='attachment; filename="ditr-fictional-backup.json"')
                if path == "/":
                    title, body = "Overview", dashboard(db)
                elif path == "/scan":
                    title,body = "Receipt scan",scan.render(sess["csrf"])
                elif path in PAGES:
                    title, mod = PAGES[path]
                    body = mod.render(db)
                else: return self.emit(404, "Page not found")
            self.emit(200, frame(title,path,body,sess["csrf"],sess.pop("flash",None)))
        except (ValueError, sqlite3.Error):
            self.emit(500,"The local demo could not load this page.")

    def payload(self, kind):
        if self.headers.get_content_type() != kind: raise ValueError("Unexpected content type")
        n = int(self.headers.get("Content-Length","0"))
        if not 0 < n <= MAX_BODY: raise ValueError("Invalid request size")
        return self.rfile.read(n).decode("utf-8", "strict")

    def do_POST(self):
        path = self.resolve()
        if path is None: return
        origin = self.headers.get("Origin")
        if origin and origin != f'http://{self.headers["Host"]}':
            return self.emit(403,"Wrong origin")
        if self.headers.get("Sec-Fetch-Site") == "cross-site":
            return self.emit(403,"Wrong origin")
        key, sess = self.auth()
        if path == "/scan":
            if not sess: return self.emit(401,"Sign in first")
            try:
                content_type = self.headers.get("Content-Type","")
                n = int(self.headers.get("Content-Length","0"))
                if self.headers.get_content_type()!="multipart/form-data" or not 0 < n <= scan.MAX_IMAGE + 20_000:
                    raise ValueError("Choose a PNG or JPEG under 2 MB.")
                mime = BytesParser(policy=policy.default).parsebytes(
                    f"Content-Type: {content_type}\r\nMIME-Version: 1.0\r\n\r\n".encode()+self.rfile.read(n))
                if not mime.is_multipart(): raise ValueError("Invalid image upload.")
                fields = {}
                for part in mime.iter_parts():
                    name = part.get_param("name",header="content-disposition")
                    if name in fields: raise ValueError("Invalid image upload.")
                    fields[name] = part.get_payload(decode=True) or b""
                if not hmac.compare_digest(fields.get("csrf",b""),sess["csrf"].encode()):
                    return self.emit(403,"Invalid request token")
                transcript = scan.recognize(fields.get("image",b""))
                return self.emit(200,frame("Receipt scan",path,scan.render(sess["csrf"],transcript),sess["csrf"]))
            except ValueError as err:
                return self.emit(400,frame("Receipt scan",path,scan.render(sess["csrf"],error=str(err)),sess["csrf"]))
        try:
            if path == "/mcp":
                if not sess: return self.emit(401,"Sign in first")
                if not hmac.compare_digest(self.headers.get("X-CSRF-Token","").encode(),sess["csrf"].encode()):
                    return self.emit(403,"Invalid request token")
                req = json.loads(self.payload("application/json"))
                if not isinstance(req,dict): raise ValueError("Expected an object")
                with closing(connect(self.server.db_path)) as db:
                    db.execute("PRAGMA query_only=ON")
                    result = owner_tools.dispatch(db,req)
                return self.emit(200,json.dumps(result,ensure_ascii=False),"application/json; charset=utf-8")
            form = dict(parse_qsl(self.payload("application/x-www-form-urlencoded"),keep_blank_values=True,max_num_fields=64))
        except (ValueError, UnicodeError):
            return self.emit(400,"Invalid request")
        except sqlite3.Error:
            return self.emit(500,"Could not read the demo records")
        if path == "/login":
            now = time.monotonic()
            self.server.failures = [t for t in self.server.failures if t > now - 60]
            if len(self.server.failures) >= 10: return self.emit(429,"Wait before retrying.")
            if not hmac.compare_digest(form.get("password","").encode(),self.server.password.encode()):
                self.server.failures.append(now)
                return self.login("Incorrect password.")
            if key: self.server.sessions.pop(key,None)
            key = self.server.mint()
            return self.redirect("/",Set_Cookie=f"ditr_demo={key}; Path=/; HttpOnly; SameSite=Strict")
        if not sess: return self.emit(401,"Sign in first")
        if not hmac.compare_digest(form.get("csrf","").encode(),sess["csrf"].encode()): return self.emit(403,"Invalid request token")
        if path == "/logout":
            self.server.sessions.pop(key,None)
            return self.redirect("/login",Set_Cookie="ditr_demo=; Max-Age=0; Path=/; HttpOnly; SameSite=Strict")
        if path not in PAGES or not callable(getattr(PAGES[path][1],"post",None)):
            return self.emit(404,"Not found")
        try:
            with closing(connect(self.server.db_path)) as db, db:
                if path == "/tools": db.execute("PRAGMA query_only=ON")
                sess["flash"] = PAGES[path][1].post(db,form)
        except ValueError as e:
            sess["flash"] = str(e)
        except sqlite3.Error:
            sess["flash"] = "The record couldn’t be saved. No change was committed."
        return self.redirect(path)

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--port",type=int,default=8765)
    p.add_argument("--db",default=str(HERE/".ditr-demo.sqlite"))
    p.add_argument("--demo-password",default=os.environ.get("DITR_DEMO_PASSWORD"))
    args = p.parse_args()
    os.umask(0o077)
    password = args.demo_password or secrets.token_urlsafe(20)
    if len(password) < 10: p.error("Demo password must contain at least 10 characters.")
    init(args.db)
    with Portal(args.port,args.db,password) as server:
        print(f"DITR fictional demo at http://127.0.0.1:{server.server_port}",flush=True)
        if not args.demo_password: print(f"Owner demo password: {password}",flush=True)
        try: server.serve_forever()
        except KeyboardInterrupt: pass

if __name__=="__main__":
    main()
