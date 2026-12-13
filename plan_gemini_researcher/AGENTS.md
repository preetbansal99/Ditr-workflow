---
tags:
  - ditr
  - rules
  - ai-context
---

# DITR Automation Vault Rules (AI Entry Point)

This folder is the portable knowledge base for the **DITR Automation System** (leads, students, fees, and entries managed with Hermes agents).

## Read Order for Any AI Assistant

1. Read `00_CONTEXT.md` first to load the current system state and links.
2. Read the relevant domain notes in `brain/` for the active topic.
3. Read `chats/00_Chat_Index.md` and recent logs in `chats/` for raw discussion context.
4. Check `data/` for schemas, sample exports, and reference files.

## Folder Structure

- `00_CONTEXT.md`: Living master summary of the project, stack, status, and open questions.
- `brain/`: Source-of-truth notes organized by domain (`01_Architecture.md`, `02_Leads.md`, `03_Students.md`, `04_Fees.md`, `05_Hermes_Agents.md`, `06_Decisions_and_Open_Questions.md`).
- `chats/`: Chronological discussion logs (`YYYY-MM-DD_<topic-slug>.md`) plus `chats/00_Chat_Index.md`.
- `data/`: Sample sheets, schemas, CSV/JSON templates, and raw artifacts.

## Update Rules After Every Discussion

1. Never overwrite historical chat logs in `chats/`. Append to the active session file or create a new dated file `chats/YYYY-MM-DD_<topic-slug>.md`.
2. Add every new chat log to the top of `chats/00_Chat_Index.md`.
3. Update affected `brain/*.md` notes with confirmed facts, schemas, workflows, and decisions. Mark unconfirmed assumptions clearly as `Status: TBD`.
4. Update `00_CONTEXT.md` so a new AI session can resume with zero missing context.
5. Keep notes concise, factual, and linked with `[[wikilinks]]`.
