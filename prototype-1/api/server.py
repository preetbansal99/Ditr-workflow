"""DITR Prototype 1: SQLite-backed owner demo, defaulting to loopback.

An optional configured reverse proxy can serve the fictional prototype at a fixed
HTTPS origin. It must supply its server-side edge bearer plus X-DITR-Origin.
Browser actions still require the owner session and per-session CSRF token.
"""
from __future__ import annotations

import argparse
import hmac
import json
import mimetypes
import os
from pathlib import Path
import re
import secrets
import sqlite3
import sys
from contextlib import closing
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parent
WEB = ROOT / "web"
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "solo_demo"))
import app as legacy
import views
import whatsapp
import mcp_bridge

ACTIONS = {"leads": legacy.leads, "fees": legacy.ledger, "ads": legacy.ads, "drafts": legacy.drafts}
TABS = frozenset({"overview", "activity", "leads", "calendar", "fees", "ads", "settings"})
ASSET = re.compile(r"(?:/assets)?/([a-z][a-z0-9_-]*\.(?:js|css|svg|woff2|png|webp))")
CSP = ("default-src 'none'; style-src 'self' 'unsafe-inline'; script-src 'self'; "
       "connect-src 'self'; img-src 'self' data:; font-src 'self'; frame-ancestors 'none'; "
       "form-action 'self'; base-uri 'none'; object-src 'none'")
JSON = "application/json; charset=utf-8"

def config():
    origin, edge = os.environ.get("DITR_ORIGIN", ""), os.environ.get("DITR_EDGE_TOKEN", "")
    if not origin and not edge:
        return "", ""
    if not re.fullmatch(r"https://[A-Za-z0-9.-]+(?::[0-9]{1,5})?", origin):
        raise ValueError("DITR_ORIGIN must be a canonical HTTPS origin without a trailing slash.")
    if not re.fullmatch(r"[A-Za-z0-9._~-]{32,256}", edge):
        raise ValueError("DITR_EDGE_TOKEN must be a server-side URL-safe secret of at least 32 characters.")
    return origin, edge

class Server(legacy.Portal):
    def __init__(self, port, db, password, origin="", edge="", mcp_token=""):
        super().__init__(port, db, password)
        self.RequestHandlerClass = Handler
        self.origin, self.edge, self.mcp_token = origin, edge, mcp_token

class Handler(legacy.Handler):
    def emit(self, status, body, kind="text/html; charset=utf-8", **headers):
        if isinstance(body, str) and kind.startswith("text/html") and 'href="/style.css"' in body:
            body = body.replace("</head>", '<link rel="stylesheet" href="/assets/workflow.css"></head>', 1)
            if self.server.origin:
                body = body.replace("Use the password printed when you started this local demo.", "Use the owner password configured for this private preview.")
        data = body.encode("utf-8") if isinstance(body, str) else body
        if self.server.origin and "Set_Cookie" in headers:
            headers["Set_Cookie"] += "; Secure"
        self.send_response(int(status))
        self.send_header("Content-Type",kind)
        self.send_header("Content-Length",str(len(data)))
        self.send_header("Cache-Control","no-store")
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Referrer-Policy","same-origin")
        self.send_header("Content-Security-Policy",CSP)
        for k,v in headers.items():
            self.send_header(k.replace("_","-"),v)
        self.end_headers()
        if data:
            self.wfile.write(data)

    def reply(self, code, val):
        self.emit(code, json.dumps(val, ensure_ascii=False), JSON)

    def resolve(self):
        if not self.server.origin:
            return super().resolve()
        token = self.headers.get("Authorization","")
        if not hmac.compare_digest(token.encode(), ("Bearer "+self.server.edge).encode()) or self.headers.get("X-DITR-Origin") != self.server.origin:
            self.emit(403,"Forbidden")
            return None
        if not self.path.startswith("/") or self.path.startswith("//"):
            self.emit(400,"Invalid path")
            return None
        return urlsplit(self.path).path

    def do_GET(self):
        path = self.resolve()
        if path is None:
            return
        asset = ASSET.fullmatch(path)
        if asset and (WEB / asset[1]).is_file():
            p = WEB / asset[1]
            kind = mimetypes.guess_type(p)[0] or "application/octet-stream"
            return self.emit(200, p.read_bytes(), kind)
        if path == "/favicon.ico":
            return self.emit(204, "")
        if path != "/" and not path.startswith("/api/"):
            return super().do_GET()
        _, session = self.auth()
        if not session:
            return self.redirect("/login") if path == "/" else self.reply(401, {"error":"Sign in first."})
        if path == "/":
            return self.emit(200, (WEB / "index.html").read_bytes())
        if path == "/api/session":
            return self.reply(200, {"csrf":session["csrf"], "mode":"prototype"})
        try:
            with closing(legacy.connect(self.server.db_path)) as db:
                db.execute("PRAGMA query_only=ON")
                if path == "/api/inbox":
                    return self.reply(200, whatsapp.view(db))
                if path.startswith("/api/view/") and path.removeprefix("/api/view/") in TABS:
                    return self.reply(200, views.view(db, path.removeprefix("/api/view/")))
        except (sqlite3.Error, TypeError, ValueError):
            return self.reply(500, {"error":"Could not load the DITR records."})
        return self.reply(404, {"error":"Unknown view."})

    def do_POST(self):
        path = self.resolve()
        if path is None:
            return
        expected = self.server.origin or "http://"+self.headers["Host"]
        origin = self.headers.get("Origin")
        # The separate opt-in Site-to-backend capability is not a browser session.
        # resolve() has already required the edge secret for every remote request.
        mcp_service = bool(path == "/mcp" and self.server.origin and self.server.mcp_token
                           and not origin and not self.headers.get("Cookie")
                           and not self.headers.get("Sec-Fetch-Site")
                           and hmac.compare_digest(self.headers.get("X-DITR-MCP-Token","").encode(),
                                                   self.server.mcp_token.encode()))
        if (self.server.origin and not origin and not mcp_service) or (origin and origin != expected) or self.headers.get("Sec-Fetch-Site") == "cross-site":
            return self.reply(403, {"error":"Wrong origin."})
        action = ACTIONS.get(path.removeprefix("/api/action/")) if path.startswith("/api/action/") else None
        if path not in {"/api/inbox","/mcp"} and action is None:
            if not self.server.origin or not origin:
                return super().do_POST()
            # Parent's loopback-only origin comparison has already been made against
            # the configured HTTPS origin here. Preserve the remaining checks.
            self.headers.replace_header("Origin","http://"+self.headers["Host"])
            try:
                return super().do_POST()
            finally:
                self.headers.replace_header("Origin",origin)
        _, session = self.auth()
        if not mcp_service:
            if not session:
                return self.reply(401, {"error":"Sign in first."})
            if not hmac.compare_digest(self.headers.get("X-CSRF-Token","").encode(),session["csrf"].encode()):
                return self.reply(403, {"error":"Invalid request token."})
        try:
            req = json.loads(self.payload("application/json"))
        except (ValueError, UnicodeError, RecursionError):
            return self.reply(400, {"error":"Expected valid, size-limited JSON."})
        allowed = isinstance(req,dict) or (path=="/mcp" and isinstance(req,list))
        if not allowed:
            return self.reply(400, {"error":"Expected a JSON request object."})
        try:
            with closing(legacy.connect(self.server.db_path)) as db, db:
                if path == "/mcp":
                    db.execute("PRAGMA query_only=ON")
                    result = mcp_bridge.dispatch(db, req)
                    if result is None:
                        return self.emit(202, b"", JSON)
                    return self.reply(200, result)
                if action is not None:
                    if len(req)>64 or any(not isinstance(k,str) or not isinstance(v,str) for k,v in req.items()):
                        return self.reply(400, {"error":"Action fields must be short named text values."})
                    result = {"message":action.post(db, req)}
                else:
                    result = whatsapp.mutate(db, req)
            return self.reply(200, result)
        except ValueError as e:
            return self.reply(400, {"error":str(e)})
        except sqlite3.Error:
            return self.reply(500, {"error":"No record was saved."})

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--port",type=int,default=8782)
    p.add_argument("--db",default=str(ROOT/".ditr-prototype.sqlite"))
    p.add_argument("--demo-password",default=os.environ.get("DITR_DEMO_PASSWORD"))
    args = p.parse_args()
    os.umask(0o077)
    try:
        origin, edge = config()
    except ValueError as e:
        p.error(str(e))
    password = args.demo_password or secrets.token_urlsafe(24)
    if not 10 <= len(password) <= 256:
        p.error("Owner demo password must be between 10 and 256 characters.")
    if origin and (not args.demo_password or len(password) < 20):
        p.error("Remote mode requires a separate owner password of at least 20 characters.")
    if origin and hmac.compare_digest(edge.encode(),password.encode()):
        p.error("Don't reuse the edge token as the owner password.")
    mcp_token = os.environ.get("DITR_MCP_TOKEN", "")
    if mcp_token and (not origin or not re.fullmatch(r"[A-Za-z0-9._~-]{32,256}",mcp_token)
                      or mcp_token in {edge,password}):
        p.error("DITR_MCP_TOKEN requires remote mode and its own URL-safe secret of at least 32 characters.")
    legacy.init(args.db)
    with closing(legacy.connect(args.db)) as db, db:
        whatsapp.init(db, demo=True)
    with Server(args.port,args.db,password,origin,edge,mcp_token) as server:
        print(f"DITR Prototype 1 at http://127.0.0.1:{server.server_port}", flush=True)
        if not args.demo_password:
            print(f"Owner demo password: {password}", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass

if __name__ == "__main__":
    main()
