---
tags:
  - ditr
  - blueprint
  - mvp
  - architecture
  - sqlite
---

# 11 - Phase 1 MVP Blueprint (Low-Token Hybrid Architecture)

**Created:** 2026-12-07  
**Goal:** Move from research to a build-ready Phase 1 Lead Conversion System that minimizes token burn, supports outbound Justdial/Sheet leads, books counsellor calls, and gives the 2 Owner Numbers full WhatsApp + Google Drive control.

## 1. System Topology (2-Layer Hybrid)

1. **Layer A - Lead Engine (`ditr_worker`, Python FastAPI + SQLite):**
   - Runs 24x7 with **0 tokens** for intake, deduplication, menus, eligibility, slot booking, reminders, Sheets sync, and Drive backups.
   - Connects to WhatsApp via a swappable **Transport Adapter** (`Official Meta Cloud API` for templates + 1,000 free replies/mo, OR `WAHA whatsmeow` for secondary-SIM testing with warm-up & spintax).
   - Calls a **raw zero-tool LLM API** ONLY when a lead sends a genuine free-text doubt (payload capped at ~400 input tokens + `max_tokens: 220`).
2. **Layer B - Owner Control (`ditr-owner` Hermes Profile):**
   - Dedicated `hermes profile create ditr-owner` restricted strictly to the **2 Owner Numbers** (verified by sender JID/E.164).
   - Handles natural-language owner queries (`report`, `hot leads`, `who booked today`), live `plan.yaml` edits (with `CONFIRM` gate + Git/SQLite versioned rollback), and on-demand Drive backups.
   - Strips unused toolsets (`agent.disabled_toolsets`) to eliminate ~8.7K+ tokens of schema overhead per turn.

## 2. Local SQLite Schema (`ditr_leads.db`, WAL Mode)

```sql
PRAGMA journal_mode = WAL;
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS leads (
    lead_id           INTEGER PRIMARY KEY AUTOINCREMENT,
    phone             TEXT UNIQUE NOT NULL,          -- normalized +91XXXXXXXXXX
    name              TEXT,
    source            TEXT NOT NULL,                 -- justdial | sheet | whatsapp_inbound | website
    source_raw        TEXT,                          -- original Justdial/agent text or sheet batch ID
    course_interest   TEXT,                          -- e.g. DMLT, D Pharma, B.Sc Nursing, Distance BA
    qualification     TEXT,                          -- e.g. 10+2 PCB, 10+2 Arts, Graduate
    language          TEXT DEFAULT 'hinglish',       -- hinglish | hindi | english
    stage             TEXT DEFAULT 'NEW',            -- NEW | CONTACTED | ENGAGED | CALL_SCHEDULED | COUNSELLED | ENROLLED | DROPPED | DND
    call_slot         TEXT,                          -- e.g. 2026-12-08 10:00-12:00
    assigned_owner    TEXT,                          -- owner_1 | owner_2
    rolling_summary   TEXT DEFAULT '',               -- <= 80-word compressed state for LLM
    msg_count         INTEGER DEFAULT 0,
    last_user_msg_at  DATETIME,                      -- tracks 24h Meta service window
    next_followup_at  DATETIME,
    created_at        DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at        DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS messages (
    msg_id            INTEGER PRIMARY KEY AUTOINCREMENT,
    lead_id           INTEGER NOT NULL REFERENCES leads(lead_id),
    direction         TEXT NOT NULL,                 -- inbound | outbound
    transport         TEXT NOT NULL,                 -- cloud_api | waha
    msg_type          TEXT NOT NULL,                 -- template | button | text | system
    body              TEXT NOT NULL,
    tokens_used       INTEGER DEFAULT 0,             -- 0 for deterministic turns
    cost_inr          REAL DEFAULT 0.0,              -- estimated Meta fee in INR
    created_at        DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS courses (
    course_code       TEXT PRIMARY KEY,              -- e.g. D_PHARMA, DMLT, DIST_BA
    vertical          TEXT NOT NULL,                 -- Nursing | Paramedical | Pharmacy | Distance | Law | Education | IT | Other
    display_name      TEXT NOT NULL,
    duration          TEXT,
    eligibility       TEXT,
    university        TEXT,
    fee_summary       TEXT,                          -- verified approved range/amount (never guessed)
    key_highlights    TEXT,
    active            INTEGER DEFAULT 1
);

CREATE TABLE IF NOT EXISTS plan_versions (
    version_id        INTEGER PRIMARY KEY AUTOINCREMENT,
    changed_by        TEXT NOT NULL,                 -- owner_1 | owner_2
    change_note       TEXT NOT NULL,
    prompt_yaml       TEXT NOT NULL,
    is_active         INTEGER DEFAULT 0,
    created_at        DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS sync_state (
    key               TEXT PRIMARY KEY,
    value             TEXT NOT NULL,
    updated_at        DATETIME DEFAULT CURRENT_TIMESTAMP
);
```

## 3. 0-Token vs. Low-Token Message Flow

1. **Intake (0 tokens):**
   - Sheet poller checks `New_Leads_Inbox` every 3 min.
   - WhatsApp parser catches forwards from Justdial/agent numbers, extracts `phone`, `name`, and `course` via regex (falls back to tiny LLM only if regex misses).
   - Normalizes to `+91` 10 digits; skips existing `DND` or already-contacted leads.
2. **First Contact (0 tokens):**
   - Sends approved template (Cloud API) or warm-up paced spintax greeting (WAHA) during business hours (9:30 AM - 8:00 PM IST).
   - Offers 1-tap course vertical / call-slot buttons (`10-12`, `2-5`, `5-7`).
3. **Standard Replies (0 tokens):**
   - Button tap for slot -> updates `stage = CALL_SCHEDULED`, sends confirmation, alerts the 2 Owner Numbers, and triggers immediate Google Sheets sync.
   - Opt-out keywords (`stop`, `not interested`, `wrong number`, `band karo`) -> sets `stage = DND` immediately.
4. **Free-Text Doubts (Low-Token LLM, ~500-800 tokens/turn):**
   - Loads ONLY: compact system persona (`<= 250` tokens) + `lead.rolling_summary` + single matched row from `courses` + last 3 messages.
   - Hard guardrail: if user asks for custom discount, scholarship, campus visit, or payment confirmation -> reply politely and flag `HOT` to Owner Numbers.
   - Runs deterministic validator on outgoing text (checks banned phrases, length <= 450 chars, single clean WhatsApp bubble).
5. **24h Drop-Off Nudge (0 tokens):**
   - At hour 20 after `last_user_msg_at` (if still `ENGAGED` and not `CALL_SCHEDULED`), sends 1 polite free service reminder before the 24h window closes.

## 4. Stripped-Down `ditr-owner` Hermes Profile

- Create via: `hermes profile create ditr-owner`
- Disable all heavy/unused toolsets in `config.yaml` (`agent.disabled_toolsets`: browser, vision, image gen, web search, code execution unless needed) keeping only SQLite read/query script, `plan.yaml` editor, and Drive sync trigger.
- Configure `fallback_providers` chain: `Nous Portal Free -> OpenRouter Free -> Codex OAuth -> Local Ollama`.
- Set `/reasoning low --global`, small `SOUL.md`, and `compression.idle_compact_after_seconds`.
- Owner commands:
  - Read-only (instant, 0-token shortcut or 1 tool call): `report`, `today`, `hot`, `lead <phone>`, `spend`.
  - State-changing (requires `CONFIRM` reply + inserts row into `plan_versions`): `update plan ...`, `pause outreach`, `resume outreach`, `rollback`.

## 5. Mobile Visibility (4-Tab Google Sheet + Drive Backups)

- **Every 5-10 min (and immediately on `CALL_SCHEDULED`):** Sync worker updates 4 tabs in the Master DITR Google Sheet:
  1. `Live Leads` (Phone, Name, Source, Course, Language, Stage, Last Summary, Updated)
  2. `Scheduled Calls` (Priority queue: Call Slot, Name, Phone, Course, Doubt Summary, Assigned Owner)
  3. `Daily Stats` (Date, Leads In, Contacted, Replied, Calls Booked, Conversion %, Tokens Used, Est. WhatsApp Cost INR)
  4. `Agent Plan & Audit Log` (Version, Active?, Changed By, Note, Timestamp)
- **Nightly at 11:00 PM IST:**
  - Generate `DITR/Reports/YYYY-MM-DD.md` and send a 5-line summary to both Owner Numbers.
  - Run `sqlite3 ditr_leads.db ".backup /tmp/ditr_leads.db"`, compress to `.tar.gz`, and upload to Google Drive (`DITR/Backups/`).

## 6. Target Codebase Layout (Next Step)

```text
/Users/preetbansal/Downloads/ditr_automation/
├── ditr/                        # Obsidian vault (brain + chats + data)
└── app/                         # Phase 1 runnable codebase (to scaffold)
    ├── db/schema.sql            # SQLite schema above
    ├── worker/
    │   ├── intake_sheet.py      # Polls New_Leads_Inbox
    │   ├── intake_justdial.py   # Regex/LLM parser for Justdial WA forwards
    │   ├── router.py            # 0-token state machine + low-token LLM fallback
    │   ├── transport.py         # Swappable Meta Cloud API / WAHA adapter
    │   ├── sync_sheets.py       # 4-tab Google Sheets delta sync
    │   └── backup_drive.py      # Safe SQLite .backup + nightly Markdown report
    ├── config/
    │   ├── plan.yaml            # Versioned sales persona & rules
    │   └── courses.csv          # Verified DITR course & fee fact table
    └── main.py                  # FastAPI webhook server + scheduler
```
