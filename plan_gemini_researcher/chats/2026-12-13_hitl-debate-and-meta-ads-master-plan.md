---
tags:
  - ditr
  - chat-log
  - meta-ads
  - hitl
---

# 2026-12-13: 30-Agent Research Synthesis, HITL Debate & ₹200/Day Meta Ads Master Plan

## Summary of Decisions
1. **Rejected 100% Baileys Multi-SIM for cold outreach:** Silent cold-start drops (`NousResearch/hermes-agent#143578`), 68% annual ban rate, DoT 9-SIM Aadhaar cap, and ₹2.5k–₹5.5k/mo false economy vs. Direct Meta Cloud API.
2. **Adopted 1 AI Number + Human Reviewer + Marketing Team (Own SIMs):** AI handles 24/7 Hinglish replies, brochure/fee sharing, and 4-tier classification (`HOT` / `WARM` / `NEEDS_HUMAN` / `COLD`); Human Reviewer handles marksheets/discounts/approvals in 10–15 min 2×/day; Marketing Team calls only verified `HOT` & booked leads from their regular SIMs.
3. **10-Path Implementation Debate Winner:** Single-process **FastAPI + SQLite FTS5/WAL + DeepSeek-V4.1-Flash** core + **Telegram Inline-Button Reviewer + Protected Google Sheets (`HOT_CALL_QUEUE`)** (~200 MB RAM, ₹15–₹125/mo automation cost at 15 leads/day).
4. **₹200/Day Meta Ads Upgrades:**
   - Create WABA in **INR billing before Dec 31, 2026** (Jan 1, 2027 cutoff).
   - Switch/test **Click-to-WhatsApp (CTWA)** ads to unlock Meta's **72h–7d ₹0 Free Entry-Point window**.
   - Replace external booking website with a **Static 2-Screen Meta Native WhatsApp Flow** (35–55% completion, zero server/RSA setup).
   - Optimize Meta CAPI for **`LeadSubmitted`** (50+/wk) while logging `QualifiedLead` and `Purchase` for ROAS/Lookalikes.

## Files Created / Updated
- Created `plans/03_Meta_Ads_CTWA_and_HITL_Master_Plan.md` (includes ready-to-paste Static WhatsApp Flow JSON)
- Updated `plans/00_Plan_Index.md`, `00_CONTEXT.md`, `chats/00_Chat_Index.md`
