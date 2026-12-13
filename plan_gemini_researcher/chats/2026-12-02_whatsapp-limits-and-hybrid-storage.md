---
tags:
  - ditr
  - chat-log
  - whatsapp
  - architecture
---

# 2026-12-02 - WhatsApp Cloud API Free Limits & Hybrid Storage

**Date:** 2026-12-02  
**Participants:** User, Gemini  
**Topic:** Verify exact WhatsApp Cloud API India free tier/pricing (effective Oct 1, 2026) and design the fast local Hermes SQLite + Google Sheets/Drive sync architecture.

## New Data and Facts Shared

- User agreed with all 5 architectural recommendations (anti-ban isolation, verified truth boundaries, native persona instead of second humanizer pass, strict owner auth + versioned rollback, and hybrid Drive reporting).
- **Lead Intake Sources Confirmed:** Leads arrive in **Google Sheets/Excel** and via **WhatsApp** (standard lead messages from aggregators like **Justdial** or referral agents).
- **Exact Conversion Goal Confirmed:** **Schedule a call** (hand off warm lead + preferred call slot to DITR counsellors/owners).
- **Language Policy Confirmed:** Adaptive — AI mirrors whichever language/script the lead uses (Hinglish, Hindi, or English).
- **Meta WhatsApp Cloud API India Rates & Free Limits (Verified for Q4 2026, effective Oct 1, 2026):**
  - Direct Cloud API setup/monthly fee: **Rs. 0**.
  - Incoming messages from leads: **Free (unlimited)**.
  - Service replies (free-form AI replies inside 24h window): **1,000 free delivered messages/month per phone number** (no rollover). Beyond 1,000: **Rs. 0.1150 + 18% GST (~Rs. 0.136)** per message.
  - Outbound cold templates (Justdial/Sheet leads who have not messaged first): **0 free**. Marketing template = **Rs. 0.8631 + 18% GST (~Rs. 1.02)**; Utility template = **Rs. 0.1150 + 18% GST (~Rs. 0.136)**.
  - New business portfolio outbound limit: **250 unique users / rolling 24h** (scales to 2,000 after Meta Business Verification).
  - Click-to-WhatsApp Ads: Free entry point window up to 7 days when replied within 24h.
  - INR billing + payment method on file required by Meta (otherwise service delivery stops after the 1,000 free replies).

## Decisions Made

- **Single-message turns on Cloud API:** Send 1 concise message per reply turn instead of multi-bubble bursts to avoid multiplying per-message Cloud API charges.
- **Hybrid Storage Architecture:** Use **local SQLite (`ditr_leads.db`, WAL mode)** inside Hermes for millisecond execution, paired with an async background sync worker pushing live views to a **4-tab Google Sheet** (`Live Leads`, `Scheduled Calls`, `Daily Stats`, `Agent Plan & Audit Log`) plus nightly Markdown reports and safe SQLite `.backup` `.tar.gz` archives to Google Drive.
- **Unified Lead Deduplication:** Normalize all Sheet + Justdial/WhatsApp leads to `+91` 10-digit phone numbers in SQLite before queueing outreach.

## Changes Applied

- Updated `brain/01_Architecture.md`, `brain/02_Leads.md`, `brain/05_Hermes_Agents.md`, `brain/06_Decisions_and_Open_Questions.md`, `00_CONTEXT.md`, and `chats/00_Chat_Index.md`.

## Open Questions and Next Steps

- Confirm monthly lead volume (approximate leads/month from Justdial + Sheets) to decide between Direct Cloud API vs Hybrid/Bridge budget.
- Get 1 sample Justdial/agent WhatsApp lead message and 1 sample Sheet header row so we can build the exact parser and SQLite schema.
