# DITR solo workspace

Try the admissions workflow on one computer with **fictional data only**. One owner can record enquiries, prepare replies, enroll learners, match receipts, track expenses and compare campaign results. This demo never publishes ads, spends money, contacts students or connects to a bank, ChatGPT or Click Catcher.

## Run locally

From this folder, with Python 3.12 and SQLite support:

```sh
python3 app.py
```

Open **http://127.0.0.1:8765** on the same computer. Enter the temporary owner password printed in the terminal. Stop with Ctrl+C. The local SQLite file `.ditr-demo.sqlite` keeps your fictional records across restarts. To start a separate example without touching the first one, choose an unused filename and port:

```sh
python3 app.py --db second-demo.sqlite --port 8766
```

Only the optional image scan needs Tesseract with English language data installed locally. All other steps work without it. Do not expose the server publicly or enter real contact details, payment records, credentials or account numbers.

## Walk through one admission

1. **Leads → Import a sample CSV.** Preview the built-in rows. On a fresh database, expect one allowed lead, one blocked lead and one duplicate. Confirm once. The source and external ID identify each enquiry. Unknown permission blocks follow-up; opting out clears scheduled follow-up.
2. **Reply drafts.** Select Learner 04 before enrollment. Prepare and edit a Course A template. Review it yourself. Copying a draft only changes the clipboard; nothing is sent. The optional writing brief omits the learner's identity and edited text.
3. **Students & fees.** Add an enrollment linked to Learner 04 for Course A at ₹12,000. Note its enrollment number. Alternatively, skip straight to the existing sample enrollment **#1** on a fresh database.
4. **Receipt scan.** Choose [the fictional receipt](fixtures/fictional-receipt.png) and review the proposed fields. Or use **Stage a receipt** in Students & fees. Enter the enrollment number, ₹5,000, reference `DEMO12345`, payment time **12 Dec 2026, 11:00 IST**, and receiving alias **Main**. Stage it. The balance must still show ₹12,000 due.
5. **Receipt review.** Simulate checking a separate receiving-bank entry. Try ₹4,000 first: a mismatch must stay pending. Then confirm ₹5,000, reference `DEMO12345`, **Main**, posted **12 Dec 2026, 11:01 IST**. The result is **₹5,000 verified and ₹7,000 due** for that enrollment. Staging the same reference again must not double-count it.
6. **Outgoing expenses.** Record ₹1,000 for a fictional supplier using a different reference, e.g. `OUT12345`. The student's ₹7,000 due stays unchanged. This logs a past expense; it does not send money.
7. **Meta Ads.** Compare the campaign with the original lead date. Verified fees follow that date, not the bank posting date. The seeded 12 Dec report is ₹184.50 against a ₹200/day planning baseline. A missing report is not ₹0. Campaign drafts and spend reports do not create expenses or change live settings.
8. **ChatGPT tools.** Check the same enrollment number, student count, expenses, follow-ups or a day's Meta totals. These are local, read-only lookups. The `/mcp` endpoint demonstrates a limited JSON-RPC interface with an owner session and CSRF token, not an installed plugin.

**Download backup** exports an unencrypted JSON snapshot. Keep it private. It excludes sign-in sessions, receipt images, temporary lead previews and the reply scratchpad. The demo does not validate actual bank credits: the owner simulates that review. Rehearse a downloaded export in an isolated in-memory database with `python3 verify_backup.py /path/to/ditr-fictional-backup.json`. It never overwrites the running database.

## Verify changes

```sh
python3 -m unittest discover -v
python3 test_workflow.py
```

The second command runs only the integration cases. Each starts the real HTTP server on an ephemeral loopback port with a new temporary database. The cases cover session controls, preview and duplicate handling, opt-out, course counts, ad reports, unmatched and duplicate receipts, expenses, invalid images, read-only answers and persistence across restart. They do not test browser layout, a live account, or real financial transactions.

## Before a live switch

Keep the current agency route intact until ownership, lead source, permissions, exports, spend and overlapping records reconcile. Use one approved budget, not two concurrent campaigns. Production still needs secure hosting, durable owner authentication, recovery and retention controls, real reconciliation and a separately approved integration for each live service.

See the [solo pilot](../plan_chatgpt/07-solo-ditr-build-plan.md), [Meta plan](../plan_chatgpt/08-meta-ads-and-leads.md) and [Click Catcher cutover checklist](../plan_chatgpt/09-click-catcher-cutover.md).
