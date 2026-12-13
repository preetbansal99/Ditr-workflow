---
tags:
  - ditr
  - chat-log
  - hermes
  - architecture
---

# 2026-12-02 - Hermes Lead Agent & 3-Number Plan

**Date:** 2026-12-02  
**Participants:** User, Gemini  
**Topic:** Architecture review for DITR's 3-number Hermes WhatsApp lead conversion agent, owner control channel, reply humanizer, and Google Drive mobile visibility/backups.

## New Data and Facts Shared

- **3-Number Architecture:**
  - **1 Agent Number** attached to Hermes Agent: messages all leads, clears doubts, and works to convert leads into admissions.
  - **2 Owner Numbers:** authorized to message the agent to modify the active plan/strategy and request work/progress reports.
- **Reply Style:** User wants a humanizer applied to each outgoing reply so messages feel natural.
- **Backup & Mobile Access:** Local backup ready alongside Hermes, plus upload to **Google Drive** so the user can inspect all work and reports from mobile.

## Architectural Gaps & Recommendations Raised

1. **WhatsApp Ban Risk:** Cold bulk messaging from an unofficial WhatsApp bridge risks permanent ban. Recommend isolating automation on a non-primary number, using Official WhatsApp Cloud API (or strict rate limits, random delays, business-hours window, and opt-out rules if using a bridge).
2. **Conversion Guardrails ("in any possible way"):** Unconstrained sales prompts risk hallucinated fees, fake discounts, or wrong affiliation claims. Require a verified Knowledge Base + hard escalation to Owner Numbers for discounts, scholarships, campus visits, or payment confirmation.
3. **Owner Auth & Plan Safety:** Authenticate Owner Numbers strictly at the gateway/JID level, separate read-only commands from plan edits, require `CONFIRM` before overwriting prompts, and version plan changes.
4. **Humanizer vs. Native Persona + Multi-Bubble:** A second humanizer LLM pass doubles latency/cost and can distort exact fee numbers. Recommend baking Hinglish/counsellor persona + few-shot real DITR replies into the primary prompt, splitting long replies into 2-3 short bubbles with natural delays, and running a deterministic fact/length validator.
5. **Mobile-Friendly Drive Sync:** Use Google Sheets (live CRM view on mobile) + daily Markdown reports + safe SQLite `.backup` `.tar.gz` archives to Drive rather than raw live SQLite sync.

## Changes Applied

- Updated `brain/05_Hermes_Agents.md`, `brain/01_Architecture.md`, `brain/06_Decisions_and_Open_Questions.md`, `00_CONTEXT.md`, and `chats/00_Chat_Index.md`.

## Open Questions and Next Steps

- Which WhatsApp integration is planned (Official Cloud API vs Baileys/Web bridge) and which of the 4 DITR numbers are assigned?
- How do leads arrive initially (CSV/Sheet dump, Meta/Google ads, Justdial/Shiksha, website form, or inbound WhatsApp)?
- What language mix do DITR leads use (Hinglish, Hindi, English, voice notes)?
- What is the exact conversion goal for the agent (book a campus visit, collect application form, trigger a counsellor call, or collect token fee)?
