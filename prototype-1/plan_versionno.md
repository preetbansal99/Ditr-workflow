# DITR Flow · plan_versionno.md
**Version:** Prototype 1 / v0.1 · 13 December 2026
**Status:** Implementation in progress. This is the working plan, not a report that integrations are live.
**Source:** `preetbansal99/Ditr-workflow`, folder `prototype-1/`, branch `prototype-1`. Git does not allow a space in a branch name. Push source to that branch only. Do not merge or publish a live business deployment as part of the branch push.

## What we're building

One private back office for one DITR owner. Keep the [current dashboard's](https://ditr-dashboard-prototype.luckyyew64.chatgpt.site) Spectra-style shell, pill navigation, icon rail, cards, typography, themes, and motion. Follow `DESIGN.md`. Replace screen-specific sample arrays with data coming from one database. Prototype fixtures remain clearly fictional; there is no student login, team management, automated outreach or collection of money. The existing preview stays available separately.

| Tab | Prototype 1 behavior |
|---|---|
| Overview | Derived totals for open leads, follow-ups, enrollments, verified fees and outstanding fees. Spend and lead-source panels display real database values or an honest empty state. |
| Activity | Database-backed log of lead, receipt and reporting events. Readable statuses, filters and detail where supported. |
| Leads | Manual intake and reviewed CSV import with deduplication. Show source, owner-selected stage, next follow-up, and consent status. Opt-outs stop outreach. No dependency on Click Catcher. |
| Schedule | Follow-ups and due items based on stored dates, with date navigation. Not a live calendar integration. |
| Fees | Enrollment balances, pending receipt review, verified receipts, and expenses shown separately. An uploaded screenshot can prefill a draft locally; it does not prove payment. Confirm with the receiving account/bank record before giving credit. |
| Ads | Local reports/drafts only. Track reported spend, leads, enrollments and verified fees by campaign where attribution is known. Show missing spend as unknown, not ₹0. ₹200/day is an existing reporting baseline, not an instruction to set or spend a budget. |
| Inbox | Fictional WhatsApp thread → editable reply draft → visible owner review → simulated send result. No messages leave the workspace during this version's tests. |
| Settings | Appearance and reduced motion plus clear connection status, backup links and integration boundaries. Do not imply WhatsApp or ChatGPT is connected until verified. |

## ChatGPT, WhatsApp and payment boundaries

- **ChatGPT is an optional interface.** Your subscription can give you access to ChatGPT and eligible plugin features; it doesn't give the dashboard an API key or unattended model allowance. Start with read-only MCP lookups and draft help, backed by the same database. Check private Sites plugin eligibility and test the installed plugin before claiming it works in your ChatGPT. The app must remain usable without ChatGPT or DeepSeek.
- **WhatsApp starts simulated.** Phase 2 is the official WhatsApp Business Platform, not automating a personal WhatsApp tab. Verify which business owns the number, app, credentials, and messages; get the necessary access; verify signed inbound events and confirm replies on an approved test number. Use approved templates when required, enforce opt-outs, and account for pricing and service-window restrictions. No bulk messages. For a direct send, the owner must see and approve the exact recipient and text; a request to generate a draft is not a send instruction. If chat-side approval can't be verified, ChatGPT can hand off to the dashboard instead.
- **Fee records aren't payments.** Store amounts as integer paise. Pending OCR/typed entries do not affect balances. Prevent duplicate posting using a verified reference and receiving account; keep claimed and verified details separate. No card data, automatic bank access, refunds, actual transfers or live real-student onboarding in this prototype.

## Architecture that can move hosts

1. **Web interface:** static HTML/CSS/JS, with a documented HTTP data interface. Use a same-origin deployment or an authenticated proxy. For a future app, reuse the API with proper app authentication rather than embedding a server secret.
2. **Backend:** Python HTTP service and domain logic separated from UI and provider adapters. Reuse the current SQLite workflow for the prototype; store the DB on persistent storage. Use HTTPS and separate owner access controls before remotely hosting even a demo. Preserve the existing loopback entry point.
3. **Storage:** SQLite on a suitable single-host deployment now. An external database needs a specific adapter, schema migration, concurrency checks and backup restore validation. Don't claim PostgreSQL, D1, or Supabase compatibility just because the frontend is portable.
4. **ChatGPT Sites or another host:** the same frontend can be hosted independently, with a supported adapter for an authenticated backend. Sites Workers cannot run the Python server directly. Confirm the deployment's identity path, allowed external connection and private visibility. Keep production student records off the static site; don't embed them or secrets in its build.
5. **WhatsApp/Meta/AI adapters:** use server-side configuration only. The default is disabled/simulation; the repo contains no account keys, raw exports, student records, receipt images or private recordings.

## Six parallel workstreams

| Workstream | Acceptance |
|---|---|
| Data | Read views share SQLite and agree on counts, paise amounts, lead stages and due dates. |
| Dashboard | All tabs use the shared design and honest server responses. Real local actions persist; unavailable connections are labeled. |
| WhatsApp | Inbox and durable, explicitly approved simulated send. No external send route exposed by default. |
| ChatGPT/MCP | Restricted read-only tools work in a local test; document what is needed to install the private plugin. |
| Portability | Repeatable local startup and hosting instructions, authenticated service boundary, DB persistence and backup/restore constraints. |
| QA | Test unauthenticated/invalid requests, CSV dedupe, fee balance and duplicates, inbox review, display across widths, and restart behavior. Record unverified items. |

## After the branch is ready

1. Review the prototype using fictional records; guide the exact tab and workflow changes. No merge to main.
2. Confirm DITR ownership of Meta Business Portfolio, Page, ad account, billing, lead form/destination, and the WhatsApp business number. Audit how Click Catcher supplies leads; keep the current agency feed and spend untouched while testing imports. Don't revoke access or migrate billing until the replacement works.
3. Confirm hosting and access, then verify restore, audit history, retention, data minimization, and live records handling. Run a controlled WhatsApp test only after the owner authorizes the specific setup and recipient. Decide separately whether to connect a private ChatGPT plugin.
4. Approve cutover only after lead counts match over a trial period and there's a rollback. Pause or change existing campaigns, remove agency access, turn on paid services, or open live outbound sending only with a separate approved decision.

**Official references:** [Hosting a plugin with ChatGPT Sites](https://help.openai.com/en/articles/20001547-hosting-a-plugin-with-chatgpt-sites) · [WhatsApp Business Platform](https://developers.facebook.com/documentation/business-messaging/whatsapp/) · [Meta Marketing API](https://developers.facebook.com/documentation/ads-commerce/marketing-api/).
