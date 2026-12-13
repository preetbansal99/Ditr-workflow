---
tags:
  - ditr
  - research
  - competitors
  - features
---

# 07 - Market Benchmark & Features to Adopt

**Researched:** 2026-12-02  
**Goal:** Benchmark existing Indian education admission CRMs, WhatsApp AI platforms, and college fee tools to validate DITR's custom Hermes build and copy the highest-ROI workflows.

## Existing Services in India (2026)

| Category | Platforms | Typical Pricing (India) | Core Strengths |
| :--- | :--- | :--- | :--- |
| **Enterprise Education CRMs** | Meritto (NoPaperForms), ExtraaEdge, LeadSquared | Quote-based / ~Rs. 3L+/yr (LeadSquared ~US$60-100/user/mo) | Multi-source lead capture, deduplication, publisher ROI, Mio AI / Edu LLM WhatsApp + voice bots, WhatsApp Flows, Collexo fee payments |
| **SMB WhatsApp AI & CRMs** | Salesvora, AiSensy, Gallabox | Rs. 499-999/mo (Salesvora); Rs. 1,500-6,999/mo + add-ons + 15-26% Meta markup (AiSensy/Gallabox) | Shared WhatsApp inbox, AI lead qualification, broadcasts, drip sequences, Google Sheets sync |
| **College Fee Software** | FastFee, Collexo (Meritto) | Free tracking tier (FastFee) + paid WhatsApp reminder plans | Student fee ledgers, automated Day-3/7/15 overdue WhatsApp reminders, exam-deadline defaulter blasts, UPI AutoPay |

## Why Custom Hermes Wins for DITR

- **Zero SaaS / seat tax:** Avoids Rs. 18,000-3,00,000+/yr subscriptions and 15-26% WhatsApp BSP markups by connecting Hermes directly to Meta Cloud API.
- **Custom intake & control:** Supports raw Justdial/agent WhatsApp message parsing and 2-Owner-Number WhatsApp strategy edits/reports natively.
- **Full data ownership:** Local SQLite + Google Sheets/Drive + Obsidian brain.

## Top 6 Proven Features to Copy into DITR Hermes

1. **Interactive WhatsApp Buttons / Flows (from Meritto):** Let leads pick course vertical and call slot (`10-12`, `2-5`, `5-7`) in 1 tap instead of typing.
2. **Source ROI Attribution (from Meritto/ExtraaEdge):** Track exact lead source (`Justdial`, `Sheet`, `Website`, `Referral`) through to `CALL_SCHEDULED` and `ENROLLED`.
3. **Eligibility Pre-Filtering (from ExtraaEdge):** Check 10+2 stream (e.g., PCB/PCM for Pharma/Nursing) before spending counsellor call time.
4. **In-Window Drop-Off Nudge (from Meritto/Gallabox):** Send 1 automated reminder inside the 24-hour WhatsApp window if an engaged lead goes silent.
5. **Automated Overdue Fee Cadence (from FastFee — Phase 2):** Trigger Day-3, Day-7, and Day-15 WhatsApp reminders with exact pending balance and payment link before exam deadlines.
6. **Audit Trail & Role Masking (from AiSensy/Meritto):** Log every plan/fee edit and restrict admin commands strictly to the 2 Owner Numbers.
