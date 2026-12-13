---
tags:
  - ditr
  - chat-log
  - kickoff
---

# 2026-12-02 - Kickoff & Vault Setup

**Date:** 2026-12-02  
**Participants:** User, Gemini  
**Topic:** Initialize DITR Automation Obsidian brain and auto-sync workflow.

## User Requirements Shared

- Build a system for **DITR** to manage leads, fees, student data, and operational entries using **Hermes agents**.
- User will share DITR data incrementally across future discussions.
- Maintain the Obsidian vault (`/Users/preetbansal/Downloads/ditr_automation/ditr`) as a live brain updated after each discussion.
- Store discussion logs in a dedicated subfolder (`chats/`) so attaching this folder to any other AI provides complete project context.

## Actions Taken

- Created vault directories: `brain/`, `chats/`, `data/`.
- Created universal AI entry point `AGENTS.md` and master context `00_CONTEXT.md`.
- Created domain notes: `01_Architecture.md`, `02_Leads.md`, `03_Students.md`, `04_Fees.md`, `05_Hermes_Agents.md`, `06_Decisions_and_Open_Questions.md`.
- Created `chats/00_Chat_Index.md` and logged this kickoff session.
- Created Gemini skill `ditr-obsidian-brain-sync` to automate brain updates and chat logging after future discussions.

## Open Questions Raised

- Current storage/tools for DITR data (Sheets, Excel, CRM, Postgres/Supabase).
- Messaging channels (WhatsApp, Telegram, Email, Web forms) and approval flow.
- Hermes runtime location (Mac, Windows PC, or VPS).
- Preferred chat log verbosity (structured context vs verbatim transcript).
