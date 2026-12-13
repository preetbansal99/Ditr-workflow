# DITR Flow · Hosting and moving Prototype 1

**Scope:** one owner, fictional records only. Start with [the local demo](../README.md). This folder contains two ways to front the same Python service. Neither is a live deployment. A ChatGPT subscription is not a database, server process, or model API key.

| Use case | Browser entrance | Where the app runs |
|---|---|---|
| Local | Loopback with no gateway settings | One Python process and SQLite |
| A. Your own private host | Approved private access gate → [Caddy](owner.Caddyfile) | Same service on loopback behind the gate |
| B. Private ChatGPT Site | Sites sign-in → [owner-only Worker](sites/worker/index.js) → [HTTPS gateway](backend.Caddyfile) | Same service on your VM; the Site keeps no database copy |

Choose **one** browser origin per instance. The password check and app session remain in both hosting modes. The optional private Sites tool bridge is separate from the browser login. **Never** publish the Python port, put a service token in web or mobile code, or deploy this Worker outside Sites and trust the identity headers.

## Shared backend

Use the repository, including `solo_demo/`, `prototype-1/api/` and `prototype-1/web/`. From the repo root, run Python 3.12 with a persistent local disk accessible only to the service account. A disposable serverless filesystem is not a durable database. Example Linux path:

```sh
python3 prototype-1/api/server.py --port 8782 --db /var/lib/ditr/owner-demo.sqlite
```

Provision that directory with mode 0700 **outside the checkout** first. Let a service manager supply runtime secrets and restart the process. Use one process: dashboard sessions are in memory; a restart invalidates sessions but keeps records. Optional Tesseract with English data runs on this backend, not the phone. Uploading a sample receipt through a Site transmits its bytes through the Worker to this host. Use fictional images only.

| Setting | Where to set it | Value |
|---|---|---|
| `DITR_ORIGIN` | Python + A: Caddy or B: Worker | Exact visible HTTPS browser origin, lowercase, no path, port or trailing slash |
| `DITR_EDGE_TOKEN` | Python + A: Caddy or B: Worker | Same random service secret in those two places; generate at least 32 random bytes encoded as hex |
| `DITR_DEMO_PASSWORD` | Python only | Distinct owner login password, at least 20 characters in remote mode |
| `DITR_BACKEND` | B: Caddy and Worker | Separate fixed HTTPS DNS origin for this backend, no path, port or trailing slash |
| `DITR_OWNER_ID` | B: Worker only | Exact per-Site owner ID, not the email or an ID from a different Site |
| `DITR_MCP_TOKEN` | Optional B: Python and Worker only | Third independent secret, generated like the edge token. Omit from both to disable delegated tools. |

The edge injects `Authorization: Bearer <edge secret>` and `X-DITR-Origin` server-side. These are **not** user credentials. Keep request bodies, cookies, headers, generated secrets, identity values and databases out of logs, commits, screenshots, client bundles and hosting manifests. Avoid logging inbound query strings. The browser needs a host-only Secure, HttpOnly, SameSite=Strict cookie plus same-origin and CSRF checks on writes. Keep the browser and API on one origin. Do not enable permissive CORS or cache authenticated responses.

### A. Another host

Use [owner.Caddyfile](owner.Caddyfile) as a template behind an existing private gate, **not** an anonymous public port. Supply the same `DITR_ORIGIN` and edge token to the service and Caddy. Leave `DITR_MCP_TOKEN` unset. Validate with the target Caddy binary, DNS and TLS configuration before starting it:

```sh
caddy validate --config prototype-1/hosting/owner.Caddyfile --adapter caddyfile
```

Use an equivalent HTTPS reverse proxy if it preserves cookie, POST body, headers and Origin semantics. See [Caddy upstream headers](https://caddyserver.com/docs/caddyfile/directives/reverse_proxy#headers), [environment placeholders](https://caddyserver.com/docs/caddyfile/concepts#environment-variables) and [body limits](https://caddyserver.com/docs/caddyfile/directives/request_body). Do not insert app-wide edge tokens into front-end environment variables or substitute them for a private access gate.

### B. ChatGPT Sites + an external Python backend

1. Use a **private, owner-only** Site and its official Worker ESM starter. Retain the registered Site identity. Copy **only** [sites/worker/index.js](sites/worker/index.js) into the starter's `worker/index.js`. Keep its standard build and validation scripts. The starter builds `dist/server/index.js` with a default fetch handler and mirrors the registered `.openai/hosting.json`; this is not a static build. Do not upload the repository, SQLite, secrets, or a fake project ID as the Site. The Python process cannot be started inside this Worker.
2. After owner approval to deploy, first publish privately with no backend secrets and no MCP capability. Visit `/whoami` while signed in. It returns **only your own** Site-scoped ID; pin that value as `DITR_OWNER_ID` in runtime settings. A missing ID or another visitor cannot access the backend. A service bypass token is not a visitor.
3. Put [backend.Caddyfile](backend.Caddyfile) in front of loopback on the distinct HTTPS backend host; validate it as above with the filename changed. Unlike A, this gateway **never injects credentials**. It passes the Worker's headers through. Never point the Worker at the A gateway. Direct unauthenticated backend requests must return 403. Confirm an approved connection from the Worker to the fixed backend is possible. If not, use A rather than exposing secrets or the Python port.
4. Set the remaining B runtime settings above, keeping the app password on Python only. With test data, exercise sign-in and logout, all tabs, a draft, an image and an export. Verify another account, missing credentials, and a wrong Origin cannot read records or write. Test secure cookie round-tripping in the target deployment. Verify redirects are relative; the Worker [does not follow upstream redirects](https://developers.cloudflare.com/workers/runtime-apis/request/#redirect-handling) or relay unrelated cookies.
5. **Optional read-only ChatGPT tools:** see [CHATGPT.md](../CHATGPT.md). Set the independent `DITR_MCP_TOKEN` on both sides only after authorizing this access. Add `"mcp"` to the registered Site manifest's `capabilities` array, preserving other fields, then build, validate and publish privately as the owner. A delegated JSON `POST /mcp` requires Sites-supplied authenticated owner identity and no browser headers. The Worker adds `X-DITR-MCP-Token` in addition to the service bearer. The backend dispatches only the read tools on a query-only connection. Browser calls with Origin still require the normal login and CSRF token. Fail closed if the actual platform dispatch differs from the tested contract. Never send the owner's cookie to ChatGPT. Verify discovery, six tools, a fictional balance and wrong-account rejection before claiming it is connected. To disable, remove the MCP secret on both sides and remove the capability on republish.

The Site host, backend host and proxy are trusted to handle fictional records in transit. Connecting real students, messaging accounts, live ads or payments is **not** part of deployment. Production requires stronger durable owner authentication, backup recovery drills, hardened HTTP serving and upload isolation, privacy controls, audit trails and separate approval of live integrations.

## Change hosts without losing records

`/backup` is a limited JSON export, not an app restore. Use [portable_db.py](portable_db.py) for a full, same-version SQLite copy including the inbox, opt-outs, drafts and staging tables. It uses the [SQLite online backup API](https://docs.python.org/3/library/sqlite3.html#sqlite3.Connection.backup), including committed WAL pages. It checks integrity, foreign keys and required tables, and creates a new mode-0600 file. Use a **trusted** local filesystem with hard links and a private destination directory. The file is not encrypted.

1. For cutover, stop writes and retain the original. Back up to a new filename, never over an existing database or beside stale sidecars:
   ```sh
   python3 prototype-1/hosting/portable_db.py copy /var/lib/ditr/owner-demo.sqlite /private/ditr/snapshot.sqlite
   ```
2. Move the snapshot over a secure channel to approved encrypted storage. Compare the printed SHA-256 with `sha256sum` or `shasum -a 256` **before opening the copy**. Check it on the new host:
   ```sh
   python3 prototype-1/hosting/portable_db.py check /private/ditr/snapshot.sqlite
   python3 prototype-1/hosting/portable_db.py copy /private/ditr/snapshot.sqlite /var/lib/ditr/rehearsal.sqlite
   ```
3. Run the same app revision against the rehearsal copy with `--db`. Confirm course counts, verified paid/outstanding fees, due follow-ups, suppressed contacts, draft queue and ad spend agree. The checker tests structural integrity, not these business totals. Sign in afresh. Switch the endpoint only after verification. Do not run two writers on separate copies. If checks fail, keep the original host and investigate before accepting new writes.

**Not a PostgreSQL/D1 switch.** Moving to another database engine requires a persistence adapter, translated constraints, transaction tests, imports preserving original keys, paise and timestamps, and reconciliation before cutover. There is no `DATABASE_URL` shortcut. A separate app can reuse the [HTTP contract](../README.md#http-contracts) through an appropriate authenticated backend. A native app still needs a supported identity flow; never distribute a shared secret in an app.

## Run the checks

From the repository root with Python 3.12 and Node 24, no package installation:

```sh
python3 -B prototype-1/hosting/test_portable_db.py
node --test prototype-1/hosting/sites/*.test.mjs
```

The tests use new fictional databases, mocked Sites identity, and a loopback-only transport. They cover snapshot recovery, credential and route isolation, real app login, views, a test write, CSRF, logout and delegated tool reads. They don't provision DNS/TLS, launch Caddy, configure a Site, validate deployed identity injection or install a ChatGPT plugin.
