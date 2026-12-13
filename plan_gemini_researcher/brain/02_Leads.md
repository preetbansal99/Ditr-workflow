---
tags:
  - ditr
  - leads
---

# 02 - Leads Management

## Confirmed Lead Sources

- **Sheets:** Leads uploaded/pasted into Google Sheets / Excel.
- **WhatsApp Aggregator / Agent Messages:** Standard lead messages arriving on WhatsApp from Justdial and similar lead agents (parsed automatically into structured records).
- **Website & Organic (`ditrindia.com`):** `Enquiry Now`, `Apply Online`, floating `WhatsApp us` button, phone calls (`09883838324` etc.), emails, and social/Google Reviews.

## Conversion Goal & Pipeline Stages

- **Primary AI Goal:** Clear doubts and **schedule a call** with a DITR counsellor/owner.
- **Pipeline Stages:** `NEW` -> `CONTACTED` -> `ENGAGED` -> `CALL_SCHEDULED` -> `COUNSELLED` -> `ENROLLED` / `DROPPED` / `DND`
- **Language Handling:** Adaptive — mirror the lead's language (Hinglish, Hindi, or English).

## Deduplication & Required Fields

- **Primary Key:** Normalized `+91` 10-digit mobile number in local SQLite (`ditr_leads.db`).
- **Core Fields:** `lead_id`, `phone`, `name`, `source` (`justdial`, `sheet`, `whatsapp_inbound`, `website`), `course_interest`, `qualification`, `language`, `stage`, `call_slot`, `last_summary`, `next_followup_at`, `assigned_owner`, `msg_count`.
