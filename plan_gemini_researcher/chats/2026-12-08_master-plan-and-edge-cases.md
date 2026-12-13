---
tags:
  - ditr
  - chat-log
  - plans
  - edge-cases
---

# 2026-12-08 - Master Minimum-Cost Plan & 26-Point Competitor Edge-Case Audit

**Date:** 2026-12-08  
**Topic:** Created `/plans` subfolder with the synthesized 10-agent minimum-cost architecture and a 26-point competitor edge-case comparison.

## New Data and Facts Shared

- User requested storing all plans inside a dedicated `plans/` subfolder and auditing all edge cases against competitors so nothing is missed.

## Decisions Made

- **2026-12-08:** Established `/Users/preetbansal/Downloads/ditr_automation/ditr/plans/` as the canonical location for build plans and edge-case audits.
- **2026-12-08:** Added 6 critical edge-case safeguards to the master plan: multi-course `enquiries` child tracking, `human_takeover` pause/resume flag, 0-token media/voice-note router, IST business-hours outbound queue + 1-nudge cap, pre-call confirmation/reschedule buttons, and Meta payment/INR-billing/DPDP-PII guardrails.

## Changes Applied

- Created `plans/00_Plan_Index.md`.
- Created `plans/01_Master_Minimum_Cost_Architecture.md`.
- Created `plans/02_Competitor_Edge_Case_Audit.md` (26 edge cases compared against Meritto, ExtraaEdge, LeadSquared, Kit19, AiSensy, Gallabox, FastFee, and Hermes-only/OSS setups).
- Saved `brain/11_10_Agent_Architecture_Audit.md`.
- Updated `00_CONTEXT.md` and `chats/00_Chat_Index.md`.

## Open Questions and Next Steps

- Choose between **Path A (FastAPI + SQLite)** vs. **Path B (`n8n` + Postgres)**.
- Collect 1 sample Justdial lead, 1 sample Sheet header row, monthly lead volume, and internal DITR course/fee table to begin Phase 1B build.
