---
tags:
  - ditr
  - hermes
  - agents
---

# 05 - Hermes Agents Design

## 3-Number Operating Model

- **1 Agent Number:** Attached to Hermes Agent (WhatsApp). Handles outbound lead messaging, doubt resolution, adaptive language (Hinglish/Hindi/English), and booking a **scheduled call**.
- **2 Owner Numbers:** Whitelisted admin numbers (verified strictly by sender phone JID/E.164) that can request live reports, receive `CALL_SCHEDULED` / `HOT` alerts, and modify the active plan (with `CONFIRM` gate + versioned rollback).

## Planned Agents & Workers

- **Lead Intake Parser:** Polls `New_Leads_Inbox` Google Sheet and parses incoming Justdial/agent WhatsApp lead messages into local SQLite (`ditr_leads.db`).
- **Lead Conversion Agent (Primary):** Answers course/eligibility/fee doubts from verified facts, mirrors user language, and drives toward scheduling a counsellor call. Uses **1 concise message per turn** on Cloud API to preserve per-message quota.
- **Owner Command & Reporting Interface:** Serves instant stats from local SQLite and logs versioned plan changes.
- **Async Sheets & Drive Sync Worker:** Pushes lead/call deltas to Google Sheets every 5-10 min (immediately on `CALL_SCHEDULED`) and runs safe SQLite `.backup` `.tar.gz` + Daily Markdown Report uploads to Drive.
- **Student Entry Agent & Fee Agent:** Planned in next phase (details TBD).

## Guardrails

- **No Separate Humanizer LLM:** Native counsellor persona + few-shot real DITR chats + deterministic fee/length checker.
- **Minimum-Token Execution (Added 2026-12-06):** Free-plan usage limits are now enforced. Keep intake parsing, deduplication, 1-tap course/slot menus, 10+2 eligibility checks, owner stats, and sync jobs **0-token deterministic (code + SQLite)**. Invoke the LLM only for free-text doubts using a compact lead state summary and strict max-token caps.
- **Truth Boundaries:** Only quote verified fees/eligibility/affiliations; escalate custom discounts, scholarships, or payment confirmations to Owner Numbers.
- **Anti-Ban Protection:** Isolate automation off `09883838324`; enforce opt-out (`DND`), rate limits, and business hours (9:30 AM-8:00 PM IST).
