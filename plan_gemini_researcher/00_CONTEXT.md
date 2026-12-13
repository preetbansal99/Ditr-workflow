---
tags:
  - ditr
  - context
  - index
---

# DITR Automation - Master Context

**Last Updated:** 2026-12-13  
**Project Goal:** Build an automated system for **DITR (Delhi Institute of Technology & Research)** to convert ₹200/day Meta Ads leads (10–15/day → scaling to 100–200/day) using **1 AI WhatsApp number + Human Reviewer + Marketing Team (own SIMs)**, expanding later to Phase 2 student/fee ERP.

## Current Status

- **Phase:** Finalized **Plan 03 (`plans/03_Meta_Ads_CTWA_and_HITL_Master_Plan.md`)** after 30-agent research & implementation debate. Ready to create INR WABA (urgent **Dec 31, 2026** India billing cutoff), paste the Static 2-Screen WhatsApp Flow JSON, and scaffold `/Users/preetbansal/Downloads/ditr_automation/app/`.
- **Vault Path:** `/Users/preetbansal/Downloads/ditr_automation/ditr`
- **Core Workflow:** **1 Direct Meta Cloud API INR Number (CTWA 72h–7d ₹0 FEP window)** → **Single-Process FastAPI + SQLite FTS5/WAL + DeepSeek-V4.1-Flash** (~200 MB RAM, ₹15–₹125/mo at 15 leads/day) → **Static 2-Screen Meta Native WhatsApp Flow** (eligibility + callback slot) → **Telegram Inline-Button Human Reviewer** (10–15 min, 2×/day) + **1-Way Protected Google Sheet (`HOT_CALL_QUEUE`)** for Marketing Team SIMs → **Real-Time Meta CAPI** (`LeadSubmitted` optimization + `QualifiedLead`/`Purchase` reporting).
- **Next Step:** Create INR WABA before Dec 31, 2026, publish the Static 2-Screen Flow JSON in WhatsApp Manager, and scaffold the FastAPI + SQLite + Telegram worker.

## Build Plans (`/plans`)

- [[plans/00_Plan_Index|Plans Index]]
- [[plans/01_Master_Minimum_Cost_Architecture|01 - Master Minimum-Cost & Minimum-Token Architecture]]
- [[plans/02_Competitor_Edge_Case_Audit|02 - Competitor Edge-Case Audit (26 Edge Cases)]]
- [[plans/03_Meta_Ads_CTWA_and_HITL_Master_Plan|03 - Meta Ads (₹200/Day) + CTWA + Human-in-the-Loop Master Plan]] *(Active)*

## Knowledge Base Map

- [[brain/00_DITR_Profile_and_Courses|DITR Profile, Contacts, Affiliations & Courses]]
- [[brain/01_Architecture|Architecture & Stack]]
- [[brain/02_Leads|Leads Management]]
- [[brain/03_Students|Students Data & Entries]]
- [[brain/04_Fees|Fees & Payments]]
- [[brain/05_Hermes_Agents|Hermes Agents Design]]
- [[brain/06_Decisions_and_Open_Questions|Decisions & Open Questions]]
- [[brain/07_Market_Benchmark_and_Features|Market Benchmark & Features to Adopt]]
- [[brain/08_Open_Source_React_Repos|Free Open-Source React Repos (GitHub)]]
- [[brain/09_Reverse_Engineered_OSS_Blueprints|Reverse-Engineered Open-Source Blueprints]]
- [[brain/10_Kit19_Breakdown_and_OSS_Mapping|Kit19 Full Breakdown & Open-Source Mapping]]
- [[brain/11_Phase1_MVP_Blueprint|Phase 1 MVP Blueprint (Low-Token Hybrid)]]
- [[brain/11_10_Agent_Architecture_Audit|10-Agent Independent Architecture Audit]]

## Recent Chat Logs

- [[chats/00_Chat_Index|Full Chat Log Index]]
- [[chats/2026-12-08_master-plan-and-edge-cases|2026-12-08: Master Plan & 26-Point Competitor Edge-Case Audit]]
- [[chats/2026-12-07_phase1-mvp-blueprint|2026-12-07: Phase 1 MVP Blueprint & SQLite Schema]]
- [[chats/2026-12-06_hermes-free-limit-token-minimization|2026-12-06: Hermes Free-Plan Limit & Token Minimization]]
- [[chats/2026-12-02_kit19-deep-dive-and-oss-mapping|2026-12-02: Kit19 Deep Dive & Open-Source Mapping]]
- [[chats/2026-12-02_reverse-engineer-github-repos|2026-12-02: Reverse-Engineering Free GitHub Repos]]
- [[chats/2026-12-02_github-react-open-source-review|2026-12-02: GitHub Free React Open-Source Review]]
- [[chats/2026-12-02_market-benchmark-competitors|2026-12-02: Market Benchmark & Existing Services]]
- [[chats/2026-12-02_whatsapp-limits-and-hybrid-storage|2026-12-02: WhatsApp Free Limits & Hybrid Storage]]
- [[chats/2026-12-02_hermes-lead-agent-plan|2026-12-02: Hermes Lead Agent & 3-Number Plan]]
- [[chats/2026-12-02_ditrindia-website-scrape|2026-12-02: DITR India Website Scrape]]
- [[chats/2026-12-02_kickoff-vault-setup|2026-12-02: Kickoff & Vault Setup]]
