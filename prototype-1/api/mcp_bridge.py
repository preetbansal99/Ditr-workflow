"""Owner-only DITR read tools. No model, outbound transport or write tools.

HTTP: server.py checks the owner session and CSRF, then supplies a query-only
connection. Stdio: the owner starts this process with an explicit local DB path.
Never expose dispatch() as an anonymous endpoint or accept auth in arguments.
"""

import argparse
from contextlib import closing
import json
from pathlib import Path
import re
import sqlite3
import sys

SOLO = str(Path(__file__).resolve().parents[2] / "solo_demo")
if SOLO not in sys.path:
    sys.path.insert(0, SOLO)

import drafts
import owner_tools


MODERN = "2026-07-28"
LEGACY = ("2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05")
INFO = {"name": "ditr-flow-owner", "version": "0.1.0"}
GUIDANCE = ("Fictional DITR records only. Use enrollment numbers, not names. "
            "Money is INR paise. Missing spend is unknown. Drafts need owner "
            "review. No tool changes records, sends replies or verifies payments.")
PRIVATE = {"cacheScope": "private", "ttlMs": 0}
MAX_LINE = 65536

# Do not automatically enable new dashboard tools for external clients.
READS = frozenset(("enrollment_balance", "course_counts", "expense_summary",
                   "followups_due", "meta_day"))
BRIEF = {
    "name": "reply_brief",
    "description": ("Preview a generic, fictional Course A WhatsApp reply for "
                    "owner review. No recipient, inbox data, save or send."),
    "inputSchema": {
        "type": "object", "required": ["topic"], "additionalProperties": False,
        "properties": {
            "topic": {"type": "string", "enum": list(drafts.TOPICS)},
            "language": {"type": "string", "enum": list(drafts.LANGUAGES), "default": "en"},
        },
    },
    "annotations": {"readOnlyHint": True, "openWorldHint": False},
}


def _error(req_id, code, message, **extra):
    return {"jsonrpc": "2.0", "id": req_id,
            "error": {"code": code, "message": message, **extra}}


def _result(req_id, **data):
    return {"jsonrpc": "2.0", "id": req_id, "result": {
        "resultType": "complete", "_meta": {"io.modelcontextprotocol/serverInfo": INFO},
        **data,
    }}


def _failed(req_id, message):
    return _result(req_id, isError=True, content=[{"type": "text", "text": message}])


def _brief(req_id, args):
    # Both choices are closed enums. No inbox/saved drafts or free-form input.
    topic, language = args.get("topic"), args.get("language", "en")
    if (args.keys() - {"topic", "language"}
            or not isinstance(topic, str) or topic not in drafts.TOPICS
            or not isinstance(language, str) or language not in drafts.LANGUAGES):
        return _failed(req_id, "Choose a listed topic and language only.")
    spec = drafts.TOPICS[topic]
    template = spec.en if language == "en" else spec.hinglish
    data = {"topic": topic, "language": language, "facts": spec.facts,
            "template": template, "review_required": True,
            "source": "/drafts", "faq": drafts.SOURCE}
    text = f"Draft for review only. Nothing sent. {drafts.SOURCE}\n{template}\nSource: /drafts"
    return _result(req_id, isError=False, structuredContent=data,
                   content=[{"type": "text", "text": text}])


def dispatch(db, request):
    """Handle a single pre-authorized JSON-RPC object; None means no reply."""
    if not isinstance(request, dict) or request.get("jsonrpc") != "2.0":
        return _error(None, -32600, "Expected one JSON-RPC 2.0 request.")
    req_id, method = request.get("id"), request.get("method")
    if (not isinstance(method, str) or not method
            or request.keys() - {"jsonrpc", "method", "id", "params"}):
        return _error(None, -32600, "Invalid request.")
    if "id" not in request and method.startswith("notifications/"):
        return None  # initialized/cancelled; no pending work to resume.
    if not ((type(req_id) is int and abs(req_id) <= owner_tools.MAX_ID)
            or (isinstance(req_id, str) and len(req_id) <= 128 and req_id.isprintable())):
        return _error(None, -32600, "Invalid request ID.")
    params = request.get("params", {})
    if not isinstance(params, dict) or not isinstance(params.get("_meta", {}), dict):
        return _error(req_id, -32602, "Expected named parameters.")
    meta = params.get("_meta", {})
    version = meta.get("io.modelcontextprotocol/protocolVersion", MODERN)
    if not isinstance(version, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", version):
        return _error(req_id, -32602, "Invalid protocol version.")
    if version != MODERN:
        return _error(req_id, -32022, "Unsupported protocol version.",
                      data={"supported": [MODERN], "requested": version})

    if method == "initialize":
        # Handshake for older MCP clients. Modern clients discover statelessly.
        offered = params.get("protocolVersion")
        if (not isinstance(offered, str) or not isinstance(params.get("capabilities"), dict)
                or not isinstance(params.get("clientInfo"), dict)):
            return _error(req_id, -32602, "Supply protocolVersion, capabilities and clientInfo.")
        return _result(req_id, protocolVersion=offered if offered in LEGACY else LEGACY[0],
                       capabilities={"tools": {}}, serverInfo=INFO, instructions=GUIDANCE)
    if method in {"server/discover", "tools/list", "ping"} and params.keys() - {"_meta"}:
        return _error(req_id, -32602, "Unexpected parameters.")
    if method == "ping":
        return _result(req_id)
    if method == "server/discover":
        return _result(req_id, supportedVersions=[MODERN], capabilities={"tools": {}},
                       instructions=GUIDANCE, **PRIVATE)
    if method == "tools/list":
        tools = owner_tools.dispatch(db, request)["result"]["tools"]
        selected = [t for t in tools if t["name"] in READS]
        return _result(req_id, tools=[*selected, BRIEF], **PRIVATE)
    if method != "tools/call":
        return _error(req_id, -32601, "Method not found.")
    name, args = params.get("name"), params.get("arguments", {})
    if (params.keys() - {"name", "arguments", "_meta"}
            or not isinstance(name, str) or not isinstance(args, dict)):
        return _error(req_id, -32602, "Expected a tool name and named arguments.")
    if name == BRIEF["name"]:
        return _brief(req_id, args)
    if name not in READS:
        return _error(req_id, -32602, "Unknown read tool.")

    # Reuse the same fixed queries, validation and public field projections as
    # the owner dashboard, not a second implementation of finance logic.
    response = owner_tools.dispatch(db, request)
    if "error" in response:
        if response["error"]["code"] == -32602:
            return _failed(req_id, "Check the tool arguments against its input schema.")
        return _error(req_id, -32603, "Could not read local records.")
    return _result(req_id, **response["result"])


def stdio(db, source, sink):
    """Newline-delimited UTF-8 JSON-RPC. Keep diagnostics off stdout."""
    while line := source.readline(MAX_LINE + 1):
        if len(line) > MAX_LINE:
            while line and not line.endswith(b"\n"):
                line = source.readline(MAX_LINE + 1)
            reply = _error(None, -32600, "Request exceeds 64 KiB.")
        else:
            try:
                request = json.loads(line.decode("utf-8"))
            except (ValueError, RecursionError):
                reply = _error(None, -32700, "Invalid JSON.")
            else:
                reply = dispatch(db, request)
        if reply is not None:
            print(json.dumps(reply, ensure_ascii=True, allow_nan=False), file=sink, flush=True)


def main():
    parser = argparse.ArgumentParser(description="Read-only DITR MCP stdio bridge")
    parser.add_argument("--db", required=True, type=Path, help="Existing prototype SQLite file")
    args = parser.parse_args()
    try:
        path = args.db.resolve(strict=True)
        if not path.is_file():
            parser.error("Expected an existing database file.")
        with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as db:
            db.row_factory = sqlite3.Row
            db.execute("PRAGMA trusted_schema=OFF")
            db.execute("PRAGMA query_only=ON")
            db.execute("SELECT 1 FROM enrollments LIMIT 1")
            stdio(db, sys.stdin.buffer, sys.stdout)
    except (OSError, sqlite3.Error):
        parser.error("Cannot open the prototype database. Initialize the dashboard first.")


if __name__ == "__main__":
    main()
