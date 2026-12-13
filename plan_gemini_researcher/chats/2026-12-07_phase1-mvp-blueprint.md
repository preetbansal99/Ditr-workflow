---
tags:
  - ditr
  - chat-log
  - blueprint
  - mvp
---

# 2026-12-07 - Phase 1 MVP Blueprint & SQLite Schema

**Date:** 2026-12-07  
**Participants:** User, Gemini  
**Topic:** Resumed after Dec 6 Hermes token-minimization research; drafted the build-ready Phase 1 MVP technical blueprint, SQLite schema, 0-token state machine, `ditr-owner` Hermes profile spec, and codebase layout.

## New Data and Facts Shared

- User resumed with `continue` after the Dec 6 findings on Nous Portal free-plan limits and Hermes WhatsApp template limitations (error `131047`).

## Decisions Made

- Formalized the 2-layer Phase 1 MVP architecture in `brain/11_Phase1_MVP_Blueprint.md`:
  - **Layer A (`ditr_worker`):** Python FastAPI + SQLite (`ditr_leads.db`, WAL mode) + swappable `Meta Cloud API` / `WAHA` transport + 0-token deterministic routing + raw zero-tool LLM fallback (~500-800 tokens/turn) for free-text doubts.
  - **Layer B (`ditr-owner` Hermes Profile):** Stripped-down Hermes profile for the 2 Owner Numbers with `disabled_toolsets`, `fallback_providers`, `CONFIRM`-gated plan edits, and versioned rollback.
- Defined the complete 5-table SQLite schema (`leads`, `messages`, `courses`, `plan_versions`, `sync_state`), 4-tab Google Sheet sync, nightly Drive `.backup` `.tar.gz` job, and `/Users/preetbansal/Downloads/ditr_automation/app/` codebase layout.

## Changes Applied

- Created `brain/11_Phase1_MVP_Blueprint.md` and `chats/2026-12-07_phase1-mvp-blueprint.md`.
- Updated `chats/00_Chat_Index.md` and `00_CONTEXT.md`.

## Open Questions and Next Steps

- Confirm whether to scaffold `/Users/preetbansal/Downloads/ditr_automation/app/` now and which WhatsApp transport to wire first (`Meta Cloud API` or `WAHA` local test).
- Collect verified DITR course fees (`courses.csv`) and 1 sample Justdial WhatsApp lead message.
