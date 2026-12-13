---
tags:
  - ditr
  - reverse-engineering
  - github
  - architecture
---

# 09 - Reverse-Engineered Open-Source Blueprints (GitHub)

**Researched:** 2026-12-02  
**Context:** User clarified "rea" = **reverse engineer repo**. Reviewed free open-source WhatsApp reverse-engineered protocol gateways, self-hosted WhatsApp CRMs, and education ERPs to extract proven architecture patterns for DITR's Hermes system.

## 1. Reverse-Engineered WhatsApp Protocol & Gateway Layer

| Repo | Stack / Engine | Services & Architecture |
| :--- | :--- | :--- |
| `WhiskeySockets/Baileys` | TypeScript / Node.js (MIT, ~11.8k stars) | Core reverse-engineered WhatsApp WebSocket multi-device library (no headless browser). Handles QR auth, messages, media, typing indicators, read receipts, and groups. Maintainers warn against spam/bulk sends due to ban risk. |
| `devlikeapro/waha` (WAHA) | Docker HTTP API (`WEBJS`, `Baileys`, `whatsmeow` Go) | Single unified REST + Webhook API across 3 engines. `whatsmeow` (Go) gives much lower RAM and higher stability than Node.js. Native Chatwoot/n8n/agent webhook support. |
| `EvolutionAPI/evolution-api-lite` | TypeScript (Apache 2.0; lite archived May 2026) | Unified gateway pattern supporting both Baileys (WhatsApp Web) and Official Meta Cloud API behind one API surface. |

## 2. Full Open-Source WhatsApp CRM & Omnichannel Desks

- **`epifive/whatsapp-crm`** (`https://github.com/epifive/whatsapp-crm` — Next.js 16, React 19, Prisma, PostgreSQL):
  - **2-process architecture:** Separates real-time web app (`npm start`) from background worker (`npm run worker`) handling campaigns, QR/Baileys sessions, chatbot timers, reminders, and billing.
  - **Dual transport per number:** Official Meta Cloud API OR QR/Baileys with built-in **warm-up, pacing, daily caps, and spintax** text variation.
  - **Full CRM + AI suite:** Shared inbox, 24h window tracker, CSV import/export, drag-and-drop deals pipeline, consent tracking, flow builder (keyword/first-message/campaign triggers), BYO-key AI assistant (Gemini/OpenAI/Claude) for knowledge-base replies & summaries, signed webhooks, and Razorpay billing.
- **`chatwoot/chatwoot`** (`https://github.com/chatwoot/chatwoot`):
  - Omnichannel inbox (WhatsApp, web chat, email, social) + **Captain** AI agent for routine query automation with seamless human handoff. Pairs directly with WAHA.

## 3. Open-Source Education Admission, Student & Fee ERP

- **`frappe/education`** (`https://github.com/frappe/education` — Python, JS, Vue on Frappe/ERPNext):
  - End-to-end Indian-ready education model: `Student Applicant` -> `Admission` -> `Student` -> `Fee Structure` -> `Fee Schedule` -> `Fees` (with fee exemptions/discounts & refund journals) -> `Student Portal` (online fee payment, attendance, timetable, grades).

## 4. Exact Patterns to Reverse-Engineer into DITR's Hermes Build

1. **Transport Abstraction (from WAHA / Evolution API):** Put a thin HTTP adapter between Hermes and WhatsApp so you can plug in **WAHA (`whatsmeow`)** or **Official Meta Cloud API** without rewriting agent logic.
2. **2-Process Worker Split (from `epifive/whatsapp-crm`):** Keep live chat replies in the main Hermes loop and move Sheet polling, Justdial parsing, warm-up outbound queues, 24h drop-off nudges, Sheets sync, and nightly Drive `.backup` archives into a separate background worker.
3. **Anti-Ban Pacing + Spintax (from `epifive/whatsapp-crm`):** If running QR/WhatsApp Web on a secondary number, copy its daily warm-up ramp, randomized send delays, and spintax greeting variation.
4. **Relational Student & Fee Ledger (from `frappe/education`):** Model `leads`, `students`, `fee_structures`, `fee_schedules`, and `payments` as separate linked tables in SQLite so partial installments, discounts, and exam fees never corrupt balances.
