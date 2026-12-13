# WhatsApp inbox · Prototype 1

**No WhatsApp account is connected.** The owner can draft and review replies in the dashboard. Approval in this build records a **simulation** in SQLite; no message is transmitted, billed, or queued for later delivery. There is no live webhook route, send route, background job, browser automation, or MCP permission to send.

## Try it without a provider

1. Start the [owner demo](README.md) with an empty, disposable database and open **Inbox**. The sample messages are fictional. The first two are eligible; the third includes a stop request.
2. Draft a reply to Learner 02. Save, revise the wording and review the recipient and final text. Only the most recent saved version can be approved. Simulate approval and reload: it should appear once, never as sent or delivered.
3. On a fresh demo, opt out Learner 02 from **Leads** after saving a reply. Approval must now fail. The reverse also works: suppressing this linked contact in Inbox clears that lead's scheduled follow-up. The demo binds only the known sample lead `meta:M-002`; never infer a real link from a matching name.
4. The sample window expires after 24 hours. Restarting does **not** renew it. To rehearse later, use `--db` with a new empty filename rather than deleting existing records.

## Interface shared by future clients

The authenticated owner session is required for `GET /api/inbox`. Use `X-CSRF-Token` on `POST /api/inbox`. The server looks up the recipient from a single inbound ID. It rejects extra keys, including a supplied phone number, recipient array or live-send flag. Example request bodies, one per POST (IDs vary):

```json
{"action":"draft","message_id":1,"text":"Would a Saturday class work for you?"}
```
```json
{"action":"approve_simulated","message_id":1,"draft_id":4}
```
```json
{"action":"opt_out","message_id":1}
```

GET returns `mode` and chronological `messages`. POST adds `id`, `draft_id` and `status`. Use the returned draft ID, not a guessed one. Each edit creates a new version; identical saves reuse the active version. Repeating a completed simulation returns its original result. A new inbound, expired window or revoked permission blocks approval. `opt_out` applies to the contact, not just a single message, and cannot be reversed from this endpoint.

The inbox uses `wa_contacts`, `wa_messages` (including draft versions and approval time), and `wa_receipts`. The legacy JSON download **excludes** these tables. Use a consistent full SQLite backup for them. Caller-owned transactions must commit before reporting success.

## Before a live pilot

The server-side adapter in [api/whatsapp.py](api/whatsapp.py) is isolated from the demo. These steps require a separately approved deployment and test recipient. Do not connect this fictional database to a real inbox.

1. **Ownership and scope.** Confirm the DITR-owned Meta app, business account, number, access permissions, onboarding path and [pricing](https://developers.facebook.com/documentation/business-messaging/whatsapp/pricing). Keep tokens and signing secrets in the server's secret store only. Do not use a personal WhatsApp tab, an agent's browser session or a ChatGPT subscription as the transport.
2. **Inbound receiver.** Expose only a dedicated TLS callback. Implement [Meta's verification handshake and signed POST](https://developers.facebook.com/documentation/business-messaging/whatsapp/webhooks/create-webhook-endpoint): pass flattened GET values to `verify_challenge`, return its challenge as plain text, and reject failures. Pass the exact POST bytes and `X-Hub-Signature-256` to `ingest_webhook` with the app secret and pinned business/number IDs. Commit before HTTP 200, including duplicate deliveries. Do not log the raw body, secrets or verification query. Keep the owner API, DB and MCP private.
3. **Contact checks.** The [inbound parser](https://developers.facebook.com/documentation/business-messaging/whatsapp/webhooks/reference/messages/text) prefers business-scoped user IDs, supports numeric senders, ignores groups and marks non-text events unsupported. New senders default to unknown. A real consent ledger, audited identity matching (including changed identifiers), suppression across aliases, and owner review of opt-out language are required before enabling live replies. Keyword checks are a backstop only. No public operation grants permission. Keep inbound chat text, contacts and payment information out of ChatGPT tools; use the generic FAQ brief described in [CHATGPT.md](CHATGPT.md).
4. **Review and delivery.** Build a separate authenticated owner approval handler. Require the latest eligible message, verified permission, one exact recipient and exact reviewed text. Never accept the approval boolean, account configuration or access token from an unauthenticated caller or model. [WhatsApp policy](https://business.whatsapp.com/policy) limits free-form replies to the 24-hour customer service window. This adapter blocks expired replies rather than attempting paid templates. No bulk messaging.
5. **One attempt.** `CloudAPI` defaults to disabled. Only a trusted host can call `send_reviewed` on its own idle SQLite connection. It commits a dispatch claim before making a single [text message request](https://developers.facebook.com/documentation/business-messaging/whatsapp/messages/text-messages). A provider ID means **accepted**, not delivered. [Signed status notifications](https://developers.facebook.com/documentation/business-messaging/whatsapp/webhooks/reference/messages/status) track sent, delivered, read or failed. A timeout, ambiguous response or crash requires manual reconciliation; do not auto-retry. Verify receiver replay, status ordering, durable recovery, access control and retention on an isolated provider test setup before any live rollout.

Offline checks from the repo root: `python3 -m unittest discover -s prototype-1/tests -p test_whatsapp.py -v`. All HTTP transport in those tests is mocked.
