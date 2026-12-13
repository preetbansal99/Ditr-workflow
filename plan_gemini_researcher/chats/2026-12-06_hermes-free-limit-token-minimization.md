---
tags:
  - ditr
  - chat-log
  - token-optimization
---

# 2026-12-06 - Hermes Free-Plan Usage Limit & Token Minimization

**Date:** 2026-12-06  
**Topic:** New free-plan usage limit on Hermes Agent; shifting DITR automation planning to minimum-token execution.

## New Data and Facts Shared

- A usage limit has been added to the free plan used with Hermes Agent.
- The DITR automation system must now be engineered to consume the minimum number of tokens per lead and per daily operation.

## Decisions Made

- **2026-12-06:** Treat **minimum token usage** as a core architectural constraint across all DITR Hermes workflows (deterministic/0-token code paths for intake, deduplication, menu routing, eligibility checks, slot booking, and owner reporting; invoke LLM strictly for genuine free-text doubts with compact state).

## Changes Applied

- Created `chats/2026-12-06_hermes-free-limit-token-minimization.md` and indexed it in `chats/00_Chat_Index.md`.
- Updated `brain/05_Hermes_Agents.md` with the token-minimization constraint.
- Updated `brain/06_Decisions_and_Open_Questions.md` and `00_CONTEXT.md`.

## Open Questions and Next Steps

- Confirm the exact free-plan quota/rate limit (tokens/day, requests/day, or provider tier) so we can size the per-lead token budget.
- Design the low-token execution architecture (0-token state machine + selective LLM fallback + rolling lead summary) before locking lead volume, sample Justdial/Sheet formats, and internal fee data.

## 00:36 IST — Verified Hermes / Nous Portal Free-Plan Limits (Web & Reddit Research)

- **Nous Portal Free Tier ($0/mo):** Free models only, $0 monthly credits, standard rate limits (**50 RPM / 500,000 TPM** on API docs), plus **daily and weekly rolling usage windows** (introduced Oct 2026, Hermes v0.22.0–v0.22.5). Exact per-window token caps are dynamic and shown in-app (`% left · resets` chip, `hermes portal info`, or `plan-usage` plugin). When hit, Hermes stops the turn immediately with a reset timestamp instead of looping.
- **Alternative Free / Included Providers:**
  - **OpenRouter Free:** 20 RPM, 50 req/day (1,000 req/day after a one-time $10 credit top-up).
  - **Gemini API Free:** ~5 RPM / 100k TPM + daily cap (too tight for multi-tool agent loops).
  - **ChatGPT Plus / Codex OAuth:** Shared 5-hour and weekly rolling windows.
  - **Local (`llama.cpp` / Ollama):** 0 rate limits, 0 cost.
- **Recommended DITR Low-Token Architecture:**
  1. **0-Token Deterministic Layer:** Handle Justdial/Sheet intake parsing, `+91` dedupe, 1-tap course/slot menus, 10+2 eligibility checks, 24h nudges, Sheets/Drive sync, and Owner `/stats` in pure code + SQLite.
  2. **Lean LLM Layer (Free-Text Doubts Only):** Pass only a compact lead state card + single matched course row from SQLite (no full chat history or full catalog), short `soul.md`, and strict `max_tokens`.
  3. **Reset-Aware `fallback_providers` Chain in `config.yaml`:** Nous Portal Free -> OpenRouter Free / NVIDIA NIM -> Codex OAuth -> Local Ollama/`llama.cpp`.

## 03:06 IST — Hermes Profile Customization vs. Optimal Architecture Research

- **Can we build a stripped-down Hermes Profile?** Yes. `hermes profile create <name>` isolates `config.yaml`, `.env`, `SOUL.md`, `memories/`, `skills/`, `cron/`, and `state.db`.
- **Token-Cutting Knobs Verified:** `hermes prompt-size` (measure overhead), `hermes tools` + `agent.disabled_toolsets` in `config.yaml` (disabling unused toolsets cuts ~8.7K+ tokens of schema overhead per turn), `hermes skills config` (disable unused skills per platform), small `SOUL.md` + `context_file_max_chars`, `/reasoning low --global`, and `compression.idle_compact_after_seconds`.
- **Critical Hermes WhatsApp Limitation Discovered:**
  - Hermes's built-in WhatsApp Cloud API gateway **does not support Meta pre-approved templates yet** (outbound/follow-ups outside 24h fail with error `131047`).
  - Hermes's Baileys bridge warns against outbound messaging to users who haven't messaged first and defaults to allowlist/pairing gating.
  - Marketplace WhatsApp plugin (`TimelinesAI`) is a paid third-party SaaS with 60+ tools (high token bloat).
- **Architectural Recommendation:**
  - **Best fit (Hybrid):** Use a **0-token deterministic webhook worker** (Python/FastAPI or `epifive/whatsapp-crm` / `n8n` + Meta Cloud API / WAHA) with **raw zero-tool LLM API calls** for free-text lead doubts (handles outbound Justdial/Sheet leads + templates + minimum tokens), and run a **stripped-down Hermes Profile (`ditr-owner`)** strictly for the **2 Owner Numbers** (reporting, plan edits, SQLite queries, Drive backups).
