---
tags:
  - ditr
  - architecture
  - research
  - audit
---

# 11 - 10-Agent Independent Architecture Audit (2026-12-06)

**Date:** 2026-12-06  
**Method:** 10 independent research agents audited the web, GitHub, and Reddit with full autonomy to find the lowest-cost, lowest-token, ban-safe workflow matching DITR's 5 goals.

## Critical Late-2026 Landmines Discovered

1. **Groq Free Tier Slashed (Dec 14, 2026):** Drops to 100 req/day per model / 10 RPM — do not use as primary.
2. **Meta India WhatsApp Rules (Oct 1 & Dec 31, 2026):**
   - 1,000 free Service replies/mo/number, then ₹0.1150 + 18% GST (Meta halts delivery past 1,000 without a payment method).
   - Utility templates (₹0.1150 + GST) are billed even inside 24h windows; Marketing templates are ₹0.8631 + GST.
   - Indian WABAs must migrate to INR billing by **Dec 31, 2026**.
3. **Unofficial WhatsApp Clients (Baileys / WAHA / Evolution API):** 2–8 week ban lifespan on cold Justdial outreach; WhatsApp is rolling out an Unanswered Message Limit in India; Evolution API v2.4.0 added a 30-min licensing heartbeat.
4. **Hermes Agent Gaps:** ~73% fixed token overhead per default turn (~3.5k–6k even stripped) and its Cloud API adapter lacks Meta >24h template support (error `131047`).
5. **Hosting & Local AI Reality:** Oracle Always Free ARM halved to 2 OCPU / 12 GB (June 2026) with Mumbai/Hyderabad capacity lockouts; Render/Railway/Fly/Koyeb free tiers sleep; local 4B–8B LLMs on a 16 GB CPU-only Mini PC struggle with Romanized Delhi Hinglish + concurrency (~5–11 tok/s).
6. **Dead/Changed Tools:** Flowise archived (Aug 2026); Botpress retired self-hosting; Mistral API free mode returns HTTP 402 without prepaid credits.

## 10-Agent Comparison Matrix

| # | Agent / Angle | Verdict for DITR | Monthly Cost (300–500 leads) | Token Efficiency |
| :--- | :--- | :--- | :--- | :--- |
| 1 | **Custom Python (`FastAPI` + `SQLite` + `httpx`)** | **#1 Winner (Code-First)** — lowest tokens, zero framework bloat, Phase 2 native | ₹41–₹840 (Meta only; ₹0 infra/LLM) | **Best** (~1.3k–3.2k tok/lead; 0-tok menus) |
| 2 | **Self-Hosted `n8n` + Postgres** | **#1 Winner (No-Code)** — visual branching + 1-node LLM | ₹44–₹840 (Meta only; ₹0 infra/LLM) | **Best** (0-tok Switch/Code + 1 LLM node) |
| 3 | **OSS WhatsApp CRMs (`DeskcommCRM`, `wacrm`, `Chatwoot`)** | Skip as core (heavy/partial fit); optional UI add-on (`wacrm`) later | ₹518–₹1,080+ (needs 2–8 GB VPS) | Medium |
| 4 | **WhatsApp Transport (India 2026)** | **Direct Meta Cloud API** on dedicated `+91` SIM (or MSG91 ₹500/mo 0% markup for Coexistence) | ₹175 (100 leads) / ₹840 (500) / ₹3,634 (2,000) | N/A (transport layer) |
| 5 | **Free/Cheap Hinglish LLM Stack** | **Cerebras Free (`qwen3-32b`, 1M tok/day)** -> OpenRouter `:free` -> NVIDIA NIM; Paid upgrade: **Gemini 2.5 Flash-Lite** (₹20–₹132/mo) or **Sarvam 105B** | ₹0 Free / ₹20–₹132 Paid DPDP-safe | **Best** (~450 in / ~85 out per turn via FTS5) |
| 6 | **100% Local LLM (16 GB Mac / Mini PC)** | **Not viable** for 24/7 Hinglish + tool calling; use Mini PC for host only, cloud API for LLM | ₹14k hardware + ₹100/mo power (poor ROI vs ₹132/mo API) | N/A |
| 7 | **AI Agent Frameworks (Hermes vs. Others)** | **Drop Hermes for Leads & ERP**; keep stripped `ditr-owner` profile ONLY for 2 Owner numbers (or drop fully for `/stats` commands) | Saves 5×–15× LLM cost vs Hermes/OpenClaw/CrewAI | FastAPI: ~300–800 tok/turn vs Hermes: ~3.5k–6k |
| 8 | **24/7 Hosting (India 2026)** | **Delhi Refurb i5 Mini PC (₹9k–10.5k) + APC 600VA UPS (₹3.9k) + Cloudflare Tunnel** OR **Contabo VPS (~₹443/mo)** / **Hostinger Mumbai (₹599/mo)** | ₹0 (Oracle SG) / ₹85/mo power (Mini PC) / ₹443–₹599 VPS | N/A |
| 9 | **Google Apps Script Serverless** | Viable ₹0 starter if <500 leads/day, but lacks `X-Hub-Signature-256` verification & hits `302`/LockService quirks | ₹0 hosting + Meta fees | High (0-tok routing + Gemini Flash) |
| 10 | **Chatbot Flow Builders (`Typebot`, etc.)** | **Self-hosted Typebot** is best visual 0-token menu builder, but lacks outbound templates (must pair with n8n/Python) | ₹0 software + VPS + Meta fees | **Best** (0-tok menus + LLM fallback) |

## Actionable Output

Full build plan and 26-point competitor edge-case audit saved in [[plans/00_Plan_Index|plans/]]:
- [[plans/01_Master_Minimum_Cost_Architecture|01 - Master Minimum-Cost & Minimum-Token Architecture]]
- [[plans/02_Competitor_Edge_Case_Audit|02 - Competitor Edge-Case Audit (26 Edge Cases)]]
