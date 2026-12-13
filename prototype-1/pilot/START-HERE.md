# Start here · DITR-owned lead pilot

This is a fictional-data rehearsal. Do not upload an actual lead file, enter a Meta token, register a WhatsApp number, or buy ad spend while testing it.

1. **Try the ChatGPT tools.** In ChatGPT, install/connect the private **DITR Flow Tools** plugin, then ask: “Use DITR Flow Tools to check fictional enrollment #1. How much is due?” The expected tool result is **₹12,000 due**. The plugin uses a fixed fictional snapshot; it does not read your local database. [Tool examples](site/README.md)
2. **Prepare one DITR-owned ad.** In Meta Ads Manager, draft **Leads → Instant forms**, one course, one offer, one ad. Keep it unpublished while testing. Run the CSV rehearsal in the [Meta campaign guide](META-START.md). Verify the DITR Page, ad account, and access, and confirm the test form/export before committing spend. The existing ₹200/day is a baseline, not an instruction to double spend or switch off the old feed.
3. **Leave WhatsApp unconnected.** [Run the offline rehearsal](WHATSAPP-READY.md). It verifies signed input, duplicate handling, a reviewed reply, and opt-out controls. The simulated delivery receipt is not a real WhatsApp send.

## What remains before live use

- **Meta:** DITR owner creates/selects the Page, ad account and actual offer, confirms policy/privacy disclosures, approves the campaign and budget, and verifies one real test lead on the correct form. Test lead capture before changing agency access or activating a duplicate campaign. The training CSV adapter is not a production lead collector.
- **WhatsApp:** supply the business number when ready; verify its account ownership and onboarding/migration eligibility before connecting it. Configure the production webhook and exact-recipient test on a secured backend; do not reuse the prototype's fictional database.
- **ChatGPT:** verify the plugin from your own ChatGPT session. For live DITR balances, host the separate [authenticated database backend](../hosting/README.md), connect the owner-private service bridge, and test access and backup restoration before adding real records.

No merge to `main`, campaign change, third-party message, or paid service purchase is part of this rehearsal.
