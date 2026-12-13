# DITR Flow · Prototype 1

The DITR dashboard with working fictional-data workflows. The Spectra-style UI remains separate from the database, messaging adapter and MCP tools. Read [plan_versionno.md](plan_versionno.md) for the scope and [DESIGN.md](DESIGN.md) for the visual contract.

## Run from the repo root

```sh
python3 prototype-1/api/server.py
```

Open http://127.0.0.1:8782 and use the generated owner password printed in the terminal. No dependency install, account key, or paid service is required. A restart preserves SQLite records but creates a fresh session and a new generated password unless you set `DITR_DEMO_PASSWORD`. Use `--db /path/to/demo.sqlite` for an explicitly chosen writable location; keep it outside Git and use a persistent disk for a cloud VM. Keep Python bound to loopback. This prototype always contains seed data and is not suitable for real student or financial records.

Try this: open Leads → manage leads/CSV → add a fictional enquiry → go back to the dashboard and see the count. Review a receipt and confirm its reference in the fictional bank-match flow. In Inbox, open the practice message, save a reply draft, and approve the simulation. No message leaves the app.

## What is and isn't connected

- Leads, fee verification, expenses, manually recorded ad reports, drafts and follow-ups use one SQLite DB. The old `solo_demo/` routes remain usable; the dashboard uses JSON views of the same data. The ₹200/day baseline is not an ad setting.
- WhatsApp inbox and queue are simulation-only. Source adapters, if configured later, are not permission to send anything. No Meta connection, bank verification service, plugin install, or model provider is activated.
- MCP is owner-gated and read-only. ChatGPT's subscription is not a server-side model credential. See `CHATGPT.md` for the distinction and required installation/verification.
- The local app and view data API use the same owner session and CSRF. Do not publish through a raw Python port. See `hosting/` for supported deployment patterns and limitations. SQLite is supported here; external database migrations must be built and verified separately.

## HTTP contracts

Use same-origin HTTPS if running behind an explicitly configured gateway. All API responses are JSON except a successful MCP notification, which returns 202 and an empty body.

| Route | Contract |
|---|---|
| `POST /login` | Form-encoded `password`; browser stores HttpOnly owner cookie |
| `GET /api/session` | CSRF token for this owner session, not an API key |
| `GET /api/view/{overview,activity,leads,calendar,fees,ads,settings}` | Title, subtitle, metrics, table columns, rows, and view-specific data |
| `GET /api/inbox` | Local messages, draft statuses and the simulation mode |
| `POST /api/inbox` | JSON action, explicit inbound message ID, draft text or fixed reviewed draft ID, and CSRF header |
| `POST /api/action/{leads,fees,ads,drafts}` | Same domain fields as the corresponding operation forms, as JSON string values; `X-CSRF-Token` required |
| `POST /mcp` | Owner-gated JSON-RPC with `X-CSRF-Token`; no send tools |
| `GET /backup` | Versioned legacy demo export; excludes new inbox and sessions. For a full backup, stop the service and copy/verify the SQLite database separately. |

See domain form handlers in `solo_demo/` for supported actions and field names. A future native UI can reuse the HTTP shapes, but needs an appropriate identity flow; do not implement it by embedding the owner password, edge token, or Meta secrets.

## Verification

From the repo root:
```sh
python3 -m unittest discover -s solo_demo -q
python3 -m unittest discover -s prototype-1/tests -q
node --test prototype/ads/funnel.test.mjs
```

Nothing is merged into main. No source export should include the DB, credentials, recordings, receipt images, inbound live messages, or agency lead exports.
