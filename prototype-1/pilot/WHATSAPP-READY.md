# WhatsApp before number setup

**Ready for offline review only.** No phone number is needed now. No WhatsApp account, webhook URL or live sender is connected. The dashboard and ChatGPT cannot deliver a message. Nothing in the rehearsal will be sent later.

## Verify it now

From the repository root, with Python 3.11+ and no extra packages:

```sh
python3 -B prototype-1/pilot/wa_rehearsal.py
```

A pass ends with **“One mock delivery. STOP cancelled the pending reply.”** Add `--json` for a machine-readable result. A failed check exits nonzero. Run this as a separate process, not inside the application server. It accepts no account, phone, file or database parameters.

The command runs the [existing WhatsApp adapter](../api/whatsapp.py) against two short-lived, in-memory SQLite databases:

- **Signed test conversation:** the callback challenge is checked; changed bytes and a different destination fail. A fictional enquiry arrives twice but creates one record. Unknown permission blocks a reply. Only after the script supplies a fictional permission record can a draft proceed. Altering the reviewed text fails. An isolated mock accepts one attempt, and a signed mock delivery receipt survives a late “sent” event. A signed STOP cancels the next draft. Another inbound message does not silently restore permission.
- **Dashboard simulation:** a separate fictional contact can receive one simulated approval. Repeating it changes nothing. The dashboard refuses to approve the signed conversation through this shortcut. To try the UI yourself, follow [Inbox practice](../WHATSAPP.md#try-it-without-a-provider).

The mock replaces the transport before testing the sender. “Delivered” in the mock says nothing about Meta connectivity. The dashboard records only “simulated.” Run both suites when changing this logic:

```sh
python3 -B -m unittest discover -s prototype-1/pilot -p test_wa_rehearsal.py -v
python3 -B -m unittest discover -s prototype-1/tests -p test_whatsapp.py -v
```

## Later, after the owner chooses the number

1. **Confirm ownership.** Use DITR's own Meta business portfolio, not an agency login. Follow [Meta's Cloud API setup](https://developers.facebook.com/documentation/business-messaging/whatsapp/get-started) to select the WhatsApp use case, account and sender. Record the business account ID and phone number ID separately; neither is the display number. If the number is already in use, confirm its onboarding path before changing registration. Check [pricing](https://developers.facebook.com/documentation/business-messaging/whatsapp/pricing) before approving a test.
2. **Prepare a private host.** Use a clean database with backups, retention limits and owner-only access. Never promote demo rows or the fixture's permission update. Keep the app secret, a separately generated webhook verification token and the access token in a server-side secrets store, not in chat, Git, the browser or a model prompt. Pin the two IDs and a supported Graph API version. Grant only the [required permissions](https://developers.facebook.com/documentation/business-messaging/whatsapp/webhooks/overview#permissions), including `whatsapp_business_messaging` for message notifications. Keep outbound disabled.
3. **Build and deploy the receiver.** This is not a URL in the prototype. Expose only a dedicated [HTTPS callback](https://developers.facebook.com/documentation/business-messaging/whatsapp/webhooks/create-webhook-endpoint) with valid TLS. For GET, pass the verification parameters to `verify_challenge` and return only the exact challenge on success. For POST, pass the original bytes and `X-Hub-Signature-256` to `ingest_webhook` with the pinned IDs and app secret. Reject mismatches. Commit before HTTP 200, including retries. Redact the verification query, raw messages and secrets from logs. Keep the dashboard, database and MCP private.
4. **Connect inbound first.** In Meta App Dashboard → Use cases → Customize → Configuration (or WhatsApp → Configuration), enter the callback and verification token. Subscribe to the [messages field](https://developers.facebook.com/documentation/business-messaging/whatsapp/webhooks/overview#fields) and verify the [app subscription to the correct business account](https://www.postman.com/meta/whatsapp-business-platform/request/26gui66/subscribe-to-a-waba). Use an isolated account or route each permitted number separately: this decoder expects a single pinned destination. Verify one authorised test enquiry appears only once. Keep outbound disabled.
5. **Add permission records and human approval.** A Meta ad lead alone does not grant WhatsApp permission. Record proof of a specific opt-in, match the contact using verified identifiers, and apply opt-outs across aliases, channels and follow-ups. Review free-text refusals manually too. Build a separate authenticated approval action bound to one recipient, the latest eligible inbound and the exact reviewed text. Follow [WhatsApp's messaging policy](https://business.whatsapp.com/policy). This adapter only supports free-form replies inside the [24-hour service window](https://developers.facebook.com/documentation/business-messaging/whatsapp/messages/send-messages#customer-service-windows). Outside it, stop. No templates or bulk sends.
6. **Approve one controlled test separately.** Only after explicit owner approval, use an isolated test recipient and the server-side `send_reviewed` adapter. A provider ID means accepted. Confirm delivery through [signed status notifications](https://developers.facebook.com/documentation/business-messaging/whatsapp/webhooks/reference/messages/status). Verify duplicate suppression, late receipts, an expired window and opt-out handling. Disable outbound after the test. For timeouts or uncertain delivery, reconcile manually rather than retrying. Decide on a live rollout separately.

A phone number by itself does not finish steps 2–6. The production receiver, consent records, identity matching, live approval handler and provider tests still need implementation or verification. No model should have direct send access.
