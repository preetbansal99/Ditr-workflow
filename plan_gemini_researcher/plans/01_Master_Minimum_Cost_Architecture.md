---
tags:
  - ditr
  - plans
  - architecture
  - minimum-cost
---

# 01 - Master Minimum-Cost & Minimum-Token Architecture

**Last Updated:** 2026-12-08  
**Synthesized From:** 10-Agent Independent Web/GitHub/Reddit Audit (`brain/11_10_Agent_Architecture_Audit.md`)  
**Target:** Build DITR's Phase 1 (WhatsApp Lead Conversion + 3-Number Control) and Phase 2 (Student Records + Fee Reminders) at **minimum recurring INR cost**, **minimum LLM token burn**, and **zero WhatsApp ban risk**.

---

## 1. Locked Core Stack (2 Execution Paths)

| Layer | Path A — Custom Python (Recommended) | Path B — Visual No-Code Alternative |
| :--- | :--- | :--- |
| **Core Engine** | **Python 3.12 + FastAPI + Uvicorn** (~350–500 LOC) | **Self-hosted `n8n` Community Edition** (Docker) |
| **Hot Database** | **SQLite (`ditr_leads.db` in WAL mode)** via `aiosqlite` + single-writer queue | **PostgreSQL** (required for n8n concurrency) |
| **Scheduler / Cron** | **APScheduler** (`SQLAlchemyJobStore` persisted in SQLite) | `n8n` Schedule Trigger + `Wait` nodes |
| **WhatsApp Transport** | **Direct Meta WhatsApp Business Cloud API** (`httpx` / `PyWa` on Graph v26/v27) on a dedicated secondary `+91` SIM | Native `n8n` WhatsApp Business Cloud node + HTTP Request for Interactive Lists |
| **LLM Router** | **Raw zero-tool REST / LiteLLM Router** (only for free-text doubts) | Single `n8n` HTTP/LLM fallback node |
| **Mobile UI & Backup** | Batched `gspread` sync to **4-tab Google Sheet** + 6-hourly `sqlite3.backup()` to **Google Drive** | `n8n` Google Sheets + Google Drive nodes |
| **Hermes Agent Role** | **Dropped from lead loop.** Optional stripped `ditr-owner` profile ONLY for ad-hoc Owner queries (otherwise 0-token `/stats` & `/plan` commands handle owners directly) | Same (optional owner-only Hermes profile) |

**Why Path A edges out Path B:** Lowest RAM (~150 MB vs. 2 GB+), lowest token overhead (~300–800 tokens/turn), full HMAC-SHA256 webhook verification, zero CVE/Docker churn, and native Phase 2 relational fee ledgers inside SQLite. Choose Path B only if you prefer visual drag-and-drop editing over Python.

---

## 2. 0-Token Deterministic State Machine + Lean LLM Fallback

To survive free-plan rate limits and cut token consumption by **80–90%**, every inbound and outbound event passes through a **0-token layer first**:

### Layer 1: 0-Token Deterministic Operations (~75–85% of traffic)
1. **Lead Ingestion & `+91` Deduplication:**
   - **Website:** `POST /ingest/lead` (API-key protected).
   - **Justdial:** HTTPS push webhook (`/ingest/justdial`, requested via Justdial account manager) + Gmail IMAP/API poller backup for Justdial lead emails.
   - **Google Sheets / Excel:** `gspread` poll of `New_Leads_Inbox` every 3–5 min.
   - **Referral Agents:** 1:1 DM to the Agent number (`LEAD: Name | 98XXXXXXXX | Course`) or a 2-field Google Form (Meta Cloud API cannot read WhatsApp Groups).
   - **Canonical Key:** Strip spaces/dashes/`0`/`+91`, validate `^[6-9]\d{9}$`, store `+91XXXXXXXXXX` as `UNIQUE` in SQLite. Duplicate leads increment `enquiry_count` and update `last_source` without double-messaging.
2. **Interactive Menus & 1-Tap Routing (0 Tokens):**
   - Route strictly on Meta `payload_id` (e.g., `vert_paramedical`, `slot_tomorrow_11am`), never free-text button labels.
   - Use a **WhatsApp Interactive List** (up to 10 rows in 1 tap) to display all **8 DITR course verticals** cleanly without hitting the 3-button reply limit.
3. **10+2 Eligibility & Verified Fact Lookup (0 Tokens):**
   - Query local SQLite `courses` table (`course_id`, `vertical`, `university`, `duration`, `eligibility_stream`, `min_age`, `fee_structure`, `exam_fee`, `brochure_url`).
   - Exact menu taps or keyword matches (`fees`, `kitni`, `eligibility`, `address`, `call`, `brochure`, `STOP`) return verified templates in the lead's detected language (Hinglish/Hindi/English) at **0 tokens**.
4. **Owner Commands & Sync (0 Tokens):**
   - Whitelisted 2 Owner `+91` numbers text `/stats`, `/today`, `/pending`, `/pause <phone>`, `/resume <phone>`, or `/plan <course_id> <field> <value>` (gated by a 2-step `CONFIRM <code>` check + audit log).

### Layer 2: Raw Zero-Tool LLM Call (Free-Text Doubts Only)
Triggered **only** when a lead sends unscripted free text that does not match a button ID or keyword rule:
- **Zero-PII Prompting:** Strip student name and `+91` phone before sending to free-tier LLMs.
- **Minimal Context (~450–790 input tokens):**
  - Telegraphic system prompt (~180 tokens): DITR counsellor persona, mirror Hinglish/Hindi/English, strict truth boundary ("answer ONLY from injected facts; never invent fees/discounts; escalate scholarship/custom fee queries to counsellor call").
  - **SQLite FTS5 Top-1/Top-2 Course Row** (~150–250 tokens) — never inject the full 8-vertical catalog.
  - Compact lead state JSON (`{vertical, qual, lang, stage}`) + last 2 turns (~120–150 tokens).
- **Strict Output Cap:** `max_tokens=160` (~85–120 output tokens), `thinking_budget=0`, **no multi-step tool loops**.
- **Average Budget:** **0 tokens** for button-only leads; **~1,365–3,210 tokens/lead** for mixed free-text leads (vs. 15,000–40,000+ in default Hermes/agent loops).

### Layer 3: Reset-Aware LLM Failover Chain (`LiteLLM Router`)
*Critical Dec 2026 rule: Do NOT use Groq Free (slashed to 100 RPD on Dec 14, 2026) or Mistral Free (HTTP 402 without prepaid credits).*

1. **Primary (₹0/mo, no training on prompts):** **Cerebras Free Tier (`qwen3-32b`)** — 1,000,000 tokens/day, ~14,400 RPD, 30 RPM.
2. **Fallback 1 (₹0/mo):** **OpenRouter `:free` array** (`openrouter/free`, 50 RPD free or 1,000 RPD after one-time `$10` unspent deposit).
3. **Fallback 2 (₹0/mo):** **NVIDIA NIM** (`deepseek-v4.1-flash`, 40 RPM).
4. **Production DPDP-Safe Paid Primary (<₹150/mo):** **Google AI Studio Paid (`gemini-2.5-flash-lite`**, `$0.10/1M` in, `$0.40/1M` out — ~₹20–₹132/mo at 500–3,000 leads/mo, zero prompt training, strongest Delhi Hinglish) OR **Sarvam 105B** (`$0.1064/1M` in, `$0.266/1M` out — built for Indian Hinglish).
5. **Emergency 0-Token Fallback:** If all LLMs fail/429, auto-reply with a polite Hinglish template offering a 1-tap **"Schedule Counsellor Call"** button so no lead is ever dropped.

---

## 3. WhatsApp Transport & Anti-Ban Architecture (India Late-2026)

- **Dedicated Secondary `+91` SIM on Direct Meta Cloud API:** Never touch DITR's main public helpline (`09883838324`). Zero BSP markup, zero protocol-ban risk.
- **Mandatory Meta Compliance Deadlines:**
  - Attach a valid payment method **immediately** (since Oct 1, 2026, Meta halts delivery after 1,000 free Service replies/month if no payment method is on file).
  - Configure **INR billing** before **December 31, 2026**.
  - Complete **Meta Business Verification** (using AEWS/DITR docs) early to lift the starting **250 unique outbound users/24h** cap to **2,000+/24h**.
- **Template Hygiene:**
  - Keep first-touch Justdial/Sheet openers strictly transactional (*"Thank you for your enquiry at DITR regarding {{1}}..."*) or budget for Marketing (`₹0.8631 + 18% GST`) if Meta classifies cold outreach as Marketing.
  - Use **Utility templates** (`₹0.1150 + 18% GST`) strictly for confirmed call-slot reminders, >24h Owner alerts, and Phase 2 overdue fee notices.
  - Have both Owner numbers ping `/stats` once every 24h so daily alerts stay inside the free 1,000/month Service pool (`₹0`).
- **Business Hours & Opt-Out:** Enforce **9:30 AM–8:00 PM IST** for outbound pings (queue night leads for 9:35 AM IST), honor `STOP`/`DND` immediately, and cap unanswered follow-ups at 1 nudge inside 24h + max 1 template follow-up.

---

## 4. Database Schema (SQLite WAL — Phase 1 + Phase 2 Ready)

Core tables in `ditr_leads.db`:
- `leads` (`phone_e164` PK, `name`, `source`, `course_vertical`, `course_id`, `qualification`, `language`, `stage`, `human_takeover` BOOL, `dnd` BOOL, `call_slot`, `assigned_owner`, `last_user_msg_at`, `last_summary`, `enquiry_count`, `created_at`, `updated_at`)
- `messages` (`wamid` UNIQUE PK for webhook dedupe, `phone_e164`, `direction`, `msg_type`, `body`, `tokens_used`, `created_at`)
- `courses` (`course_id` PK, `vertical`, `name`, `affiliated_university`, `duration`, `eligibility_rules`, `annual_fee`, `exam_fee`, `brochure_url`, `active`)
- `owners` (`phone_e164` PK, `name`, `role`, `last_inbound_at`, `active`)
- `audit_log` (`id`, `actor_phone`, `action`, `old_value`, `new_value`, `confirmed_at`)
- **Phase 2 Tables (ready from Day 1):**
  - `students` (`student_id` PK, `phone_e164`, `name`, `course_id`, `university`, `session`, `enrollment_status`, `docs_verified`)
  - `fee_installments` (`installment_id` PK, `student_id`, `fee_type`, `amount_due`, `amount_paid`, `discount`, `due_date`, `status`, `last_reminded_at`, `reminder_stage`)

**Mobile Sync & Backups:**
- Batched `gspread` sync every 60s (immediate on `CALL_SCHEDULED`) to a **4-tab Google Sheet**: `Live Leads`, `Scheduled Calls`, `Daily Stats`, `Plan & Fee Master` (+ `Fee Ledger` in Phase 2).
- 6-hourly Python `sqlite3.Connection.backup()` -> `.tar.gz` snapshot + CSV export uploaded to Google Drive `DITR/Backups/`.

---

## 5. 24/7 Hosting & Monthly Cost Summary (INR, incl. 18% GST)

### Hosting Choice
- **Option 1 — ₹0 Start:** **Oracle Cloud Always Free** (pick **Singapore** region to avoid Mumbai/Hyderabad capacity lockouts; upgrade to PAYG with `$1` alert to prevent 7-day idle reclamation).
- **Option 2 — Best 3-Year TCO (Delhi):** **Refurbished Intel i5 Mini PC (₹8,800–₹10,500) + APC 600VA UPS (₹3,900) + Cloudflare Tunnel + Tailscale** (~₹85/mo power, ~₹15,440 2-year TCO; plug router into the same UPS).
- **Option 3 — Zero-Hardware Cloud SLA:** **Contabo Cloud VPS 10 (~₹443/mo)** or **Hostinger Mumbai KVM 1 (₹599/mo on 24-mo plan)**.

### Monthly Operating Cost (Direct Meta Cloud API, incl. 18% GST)

| Monthly Lead Volume | Meta WhatsApp Cost (INR) | LLM Cost (Free / Paid DPDP-Safe) | Hosting (Oracle / Mini PC Power / VPS) | Total Monthly Cost (INR) |
| :--- | :--- | :--- | :--- | :--- |
| **100 leads/mo** | **₹54** (Utility) – **₹175** (Marketing + follow-ups) | ₹0 / ₹10 | ₹0 / ₹85 / ₹443 | **₹54 – ₹628 / mo** |
| **500 leads/mo** | **₹200** (Utility) – **₹840** (Marketing + follow-ups) | ₹0 / ₹25 | ₹0 / ₹85 / ₹443 | **₹200 – ₹1,308 / mo** |
| **2,000 leads/mo** | **₹1,400** – **₹3,634** (incl. >1,000 Service replies) | ₹0 / ₹95 | ₹0 / ₹85 / ₹443 | **₹1,400 – ₹4,172 / mo** |

*Phase 2 Overdue Fee Reminders:* `₹0.1357` (incl. GST) per delivered Utility reminder — e.g., **500 student fee reminders/month = ₹67.85/month**.

---

## 6. Build Phases (Next Steps)

1. **Phase 1A (Data & Meta Setup):** Collect 1 sample Justdial lead, 1 sample Sheet header, and internal course/fee table; register dedicated `+91` SIM on Meta Cloud API with INR billing + Business Verification + 3 starter templates.
2. **Phase 1B (Core MVP):** Build FastAPI (or n8n) webhook + SQLite WAL + 0-token 8-vertical Interactive List + 10+2 eligibility + call-slot booking + 2-Owner `/stats` & `/plan` commands + Cerebras/Gemini LiteLLM fallback + Google Sheets/Drive sync.
3. **Phase 1C (Shadow Test -> Live):** Test 10 real DITR Hinglish transcripts, verify `STOP`/human-takeover/retry dedupe, then enable live Justdial & Sheet intake.
4. **Phase 2 (Student & Fee ERP):** Enable `students` & `fee_installments` tables, Day-3/7/15 automated Utility fee reminders, and PDF receipt generation.
