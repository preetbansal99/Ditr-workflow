---
tags:
  - ditr
  - chat-log
  - reverse-engineering
  - github
---

# 2026-12-02 - Reverse-Engineering Free GitHub Repos

**Date:** 2026-12-02  
**Participants:** User, Gemini  
**Topic:** User clarified "rea" means "reverse engineer repo". Researched free open-source reverse-engineered WhatsApp gateways, self-hosted CRMs, and education ERPs on GitHub to extract architectural blueprints for DITR.

## New Data and Facts Shared

- Clarification: "rea" = **reverse engineer repo** (not React).
- Reviewed key open-source repositories and all online services they provide:
  - **WhatsApp Protocol & Gateways:** `WhiskeySockets/Baileys` (reverse-engineered WhatsApp WebSocket), `devlikeapro/waha` (multi-engine HTTP API with `whatsmeow` Go / `Baileys` / `WEBJS`), `EvolutionAPI/evolution-api-lite` (dual Baileys + Cloud API gateway pattern).
  - **WhatsApp CRM & AI Desk:** `epifive/whatsapp-crm` (2-process web + background worker, dual Cloud API + QR warm-up/spintax, BYO-key Gemini/OpenAI/Claude AI assistant, deals pipeline, webhooks), `chatwoot/chatwoot` (omnichannel inbox + Captain AI agent).
  - **Education ERP:** `frappe/education` (Student Applicant -> Admission -> Student -> Fee Structure/Schedule/Exemption -> Student Portal).

## Decisions Made

- Extracted 4 core architectural patterns to build into DITR's Hermes system: Transport Abstraction (WAHA/Cloud API swappable), 2-Process Worker Split, Anti-Ban Warm-Up + Spintax, and Frappe-style Relational Fee Ledger.

## Changes Applied

- Created `brain/09_Reverse_Engineered_OSS_Blueprints.md` and `chats/2026-12-02_reverse-engineer-github-repos.md`.
- Updated `chats/00_Chat_Index.md` and `00_CONTEXT.md`.

## Open Questions and Next Steps

- Decide whether to start building the local SQLite schema + Hermes worker blueprint using WAHA (`whatsmeow`) or Official Meta Cloud API as the first transport adapter.
