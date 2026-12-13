---
tags:
  - ditr
  - decisions
  - open-questions
---

# 06 - Decisions & Open Questions

## Confirmed Decisions

- **2026-12-02:** Use `/Users/preetbansal/Downloads/ditr_automation/ditr` as the portable Obsidian brain for DITR automation.
- **2026-12-02:** Separate distilled knowledge (`brain/`) from chronological session logs (`chats/`) and include `AGENTS.md` + `00_CONTEXT.md`.
- **2026-12-02:** Store DITR profile, contacts, affiliations, and 8-vertical course catalog in `brain/00_DITR_Profile_and_Courses.md`.
- **2026-12-02:** Adopt 3-number model (1 Hermes agent number + 2 owner numbers) with verified truth boundaries, native persona (no second humanizer LLM), strict owner auth + rollback, and adaptive language matching.
- **2026-12-02:** Primary AI lead-agent conversion goal is **scheduling a call** with a counsellor/owner.
- **2026-12-02:** Lead intake comes from **Google Sheets/Excel** and **WhatsApp messages** (Justdial / lead agents).
- **2026-12-02:** Use **local SQLite (`ditr_leads.db`)** in Hermes for fast execution + async sync to a **4-tab Google Sheet** and scheduled Drive reports/backups for mobile access.
- **2026-12-06:** Enforce **minimum-token architecture** due to new free-plan usage limits on Hermes Agent (0-token deterministic code paths wherever possible; LLM reserved for free-text doubts).

## Open Questions

- [ ] What is the exact free-plan usage limit/quota (provider, tokens/day or requests/day) to size our per-lead token budget?
- [ ] What is the approximate monthly lead volume (leads/month) to decide between Direct WhatsApp Cloud API vs hybrid/bridge budget?
- [ ] Can you share 1 sample Justdial/agent WhatsApp lead message and 1 sample Sheet header row for parser/schema design?
- [ ] What backend or ERP powers `Center Login`, `Student Login`, and `Make Payment` on `ditrindia.com`?
- [ ] Where will Hermes run 24/7 (local Mac, Windows PC, or cloud VPS)?
