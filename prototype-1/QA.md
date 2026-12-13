# Prototype 1 · verification

Run these from the repository root (tested with Python 3.12 and Node.js). The HTTP suite launches the actual Python server on a random loopback port. Each case uses its own temporary SQLite file, generated demo password and fictional records. It does **not** open your working database, use a ChatGPT subscription, connect to WhatsApp or spend an ad budget.

```sh
python3 -B -m unittest discover -s prototype-1/tests -p test_integration.py -v
python3 -B -m unittest discover -s prototype-1/tests -v
python3 -B -m unittest discover -s prototype-1/hosting -v
python3 -B -m unittest discover -s solo_demo -v
node --test prototype/ads/funnel.test.mjs prototype-1/hosting/sites/*.test.mjs
```

The first command isolates the HTTP tests. The second already includes them; don't count them twice. For changes to the UI, also run the browser checks below.

## What the HTTP tests verify

| Scenario | Expected result |
| --- | --- |
| Owner sign-in | Logged-out API reads and writes return 401. Missing or wrong CSRF, wrong origin and cross-site writes return 403. Logout and restart invalidate the old session. |
| Shell | The owner page and referenced local JavaScript modules and stylesheets load over HTTP with the expected media types. |
| Dashboard data | Seven views have titles, metrics, columns and records. Inbox is a separate endpoint. A deliberately broken temporary lead table yields an error, not sample leads. |
| CSV → Schedule | Preview does not import. Two copies of a row and two confirmations yield one lead. Scheduling a permitted lead increases the MCP due count; opting out removes it. |
| Meta → Fees → Activity | One campaign lead initially has **unknown** spend. Reporting ₹183.70 does not create an expense. On a ₹12,000 enrollment, a pending ₹5,000.25 receipt and a mismatched bank amount give no credit. Matching it twice and re-entering the normalized reference gives one credit, ₹6,999.75 due. A ₹150.50 expense stays separate. |
| Persistence | Restarting against the same file preserves business rows, verified balances, campaign attribution, expenses and the reviewed simulated reply. The owner must log in again. |
| Move to a new file | The SQLite copy utility produces a separate, verified database. Opening that copy in the real server preserves follow-ups and inbox drafts. Changing consent in the copy leaves the source unchanged. The old cookie is invalid. |
| Invalid actions | Missing lead fields, sub-paise money, invalid field types and unsupported ad publishing do not change business records. |
| ChatGPT bridge | The six local tools are read-only. A reply brief needs review. Payment posting, outbound messaging, simulated approval and ad publishing are not tools. |
| Inbox review | Editing a saved draft invalidates its old approval. A direct send request fails. Repeating a simulated approval after a restart produces exactly one simulated reply. |
| Consent | Opting out in Leads blocks an already prepared reply in both editors. Opting out in Inbox clears the linked lead's follow-up and blocks new drafts. |
| Optional MCP service | A separate, explicitly configured server credential plus the edge token permits a read lookup, not an owner session, inbox, backup, or mutation. This is not a ChatGPT installation. |
| Private proxy mode | A simulated HTTPS origin requires the right edge credential and separate owner sign-in. The cookie gains Secure. Missing or mismatched origins on writes fail. No external proxy is contacted. |

## Browser checks before sharing a build

Start a **fresh** local instance via the [run instructions](README.md). Use fictional records and the generated owner password. These checks require a browser; HTTP success alone does not verify layout or interactions.

1. At 390, 768 and 1440 CSS pixels wide, open Overview, Activity, Leads, Inbox, Schedule, Fees, Ads and Settings. Verify readable amounts and status text, no page-wide overflow, and that overflow within tables is reachable. Check keyboard navigation, Escape, focus return and reduced motion.
2. Add a lead, schedule it, open the follow-up reminder, then return via browser Back. Verify the current count and date match the lead. Change theme and reload; appearance may persist, records must come from the server.
3. Stage a fictional receipt, cancel once, then verify against the fictional receiving record. Check that dashboard totals change only when independently matched. A screenshot is not bank confirmation.
4. Save a draft, change it, review the exact new text, and approve the simulation. Check that no screen says the message was delivered. Try a blocked contact.
5. Block a view request in browser developer tools. Verify a retry or sign-in prompt appears rather than an invented result. Unblock, retry, then sign out and check that protected records cannot be fetched.

## What passing does not prove

This is a local prototype test, not a production sign-off. No live WhatsApp delivery, live Meta campaign, receipt authenticity, real bank reconciliation, ChatGPT account installation, remote TLS termination or external database migration is verified here. The legacy JSON export is not a full restore of the inbox; preserve and independently restore-test the database before moving hosts. Never put real lead data, credentials or receipt images into the demo or Git.
