---
tags:
  - ditr
  - architecture
---

# 01 - Architecture & Stack

## Overview

System to automate DITR operations (leads, student data, fees, and daily entries) powered by Hermes agents.

## Core Components

- **Messaging / Intake Channels:**
  - 3-number WhatsApp model: 1 Hermes Agent number for lead outreach & doubt clearing + 2 Owner Numbers for reporting and live plan updates.
  - Lead intake from **Google Sheets/Excel** and **WhatsApp messages** (Justdial / aggregator / referral agents).
  - WhatsApp Cloud API India rates (verified Q4 2026): Rs. 0 platform fee direct via Meta; 1,000 free service replies/month per number (Rs. 0.115 + 18% GST after); cold outbound templates cost Rs. 0.8631 (Marketing) or Rs. 0.1150 (Utility) + 18% GST; 250 unique outbound users/24h initially (2,000 after business verification).
- **Hybrid Storage (Fast Execution + Mobile Visibility):**
  - **Hot Store (Local):** SQLite (`ditr_leads.db` in WAL mode) inside Hermes for millisecond reads/writes, phone deduplication (`+91`), stage tracking, and conversation memory.
  - **Mobile Live Dashboard:** Async worker syncs deltas every 5-10 min (and immediately on `CALL_SCHEDULED`) to a **4-tab Google Sheet** (`Live Leads`, `Scheduled Calls`, `Daily Stats`, `Agent Plan & Audit Log`).
  - **Scheduled Drive Backups:** Nightly/6-hour job uploads a Markdown daily report (`DITR/Reports/YYYY-MM-DD.md`) and a safe SQLite `.backup` `.tar.gz` snapshot (`DITR/Backups/`). Never live-sync raw SQLite files.
- **Agent Runtime:** Hermes Agent (host environment TBD: macOS / Windows / VPS).
- **Human Interface / Approvals:** 2 Owner Numbers via WhatsApp commands + Google Sheets mobile app.

## Integrations

- Website (`https://ditrindia.com` WordPress) — portals (`Center Login`, `Student Login`, `Make Payment`) backend TBD.
- Google Sheets & Google Drive API for live mobile tracking and backups.
