---
tags:
  - ditr
  - plans
  - index
---

# DITR Automation — Plans Index

**Last Updated:** 2026-12-13  
**Folder:** `/Users/preetbansal/Downloads/ditr_automation/ditr/plans`

All actionable build blueprints, stack decisions, and competitor edge-case audits live here before we write code or deploy infrastructure.

## Active Plans

1. [[plans/01_Master_Minimum_Cost_Architecture|01 - Master Minimum-Cost & Minimum-Token Architecture]]
   - Full Phase 1 (Lead Conversion + 3-Number Model) & Phase 2 (Students + Fee Reminders) blueprint synthesized from the 10-agent audit.
   - Covers Path A (`FastAPI + SQLite WAL + httpx`) vs. Path B (`n8n + Postgres`), Direct Meta Cloud API, 0-token deterministic state machine, Cerebras/OpenRouter/Gemini/Sarvam LLM failover, SQLite schema, 4-tab Google Sheet sync, Drive backups, hosting, and exact INR monthly costs.
2. [[plans/02_Competitor_Edge_Case_Audit|02 - Competitor Edge-Case Audit (26 Edge Cases)]]
   - Head-to-head comparison of **26 real-world edge cases** across DITR's planned stack vs. **Meritto / ExtraaEdge / LeadSquared**, **Kit19 / AiSensy / Gallabox**, **FastFee**, and **Hermes-Only / OSS CRMs**, with exact mitigations built into our plan so nothing is missed.
3. [[plans/03_Meta_Ads_CTWA_and_HITL_Master_Plan|03 - Meta Ads (₹200/Day) + CTWA + Human-in-the-Loop Master Plan]] *(Current Active Blueprint)*
   - Synthesizes the 10-path implementation debate and 10-track ₹200/day Meta Ads audit.
   - Locks **1 Direct Meta Cloud API INR Number + Single-Process FastAPI/SQLite/DeepSeek-V4.1-Flash + Static 2-Screen Meta Native WhatsApp Flow + Telegram Inline-Button Human Reviewer + Protected Google Sheet (`HOT_CALL_QUEUE`) + Real-Time Meta CAPI**, plus ready-to-paste WhatsApp Flow JSON and Dec 31, 2026 INR WABA checklist.

## Related Research

- [[brain/11_10_Agent_Architecture_Audit|11 - 10-Agent Independent Architecture Audit]]
- [[brain/07_Market_Benchmark_and_Features|07 - Market Benchmark & Features to Adopt]]
- [[brain/10_Kit19_Breakdown_and_OSS_Mapping|10 - Kit19 Full Breakdown & Open-Source Mapping]]
- [[00_CONTEXT|Master Context]]
