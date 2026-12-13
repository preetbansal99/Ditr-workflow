---
tags:
  - ditr
  - plans
  - edge-cases
  - competitors
---

# 02 - Competitor Edge-Case Audit (26 Real-World Edge Cases)

**Last Updated:** 2026-12-08  
**Purpose:** Stress-test DITR's planned stack (`plans/01_Master_Minimum_Cost_Architecture.md`) against every real-world failure mode handled (or missed) by Indian competitors—**Meritto / ExtraaEdge / LeadSquared** (Enterprise EdTech), **Kit19 / AiSensy / Gallabox / Salesvora** (SMB BSPs), **FastFee** (Fee ERP), and **Hermes-Only / OSS CRMs** (`epifive/whatsapp-crm`, `Chatwoot`)—so zero edge cases slip through.

---

## A. Lead Intake & Deduplication Edge Cases

| # | Edge Case | Enterprise (Meritto / ExtraaEdge / LeadSquared) | SMB / BSP (Kit19 / AiSensy / Gallabox) | Hermes-Only / Basic Bot | DITR Planned Mitigation |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **1** | **Duplicate lead across Justdial + Website + Sheet** (`98xxx`, `098xxx`, `+91-98xxx`) | Auto-merges by normalized mobile + logs multi-source attribution | Often creates duplicates unless custom rules set; weak source attribution | No native `+91` dedupe across Sheets + WA | **Canonical E.164 (`+91XXXXXXXXXX`) PK in SQLite**; duplicates increment `enquiry_count` & log `secondary_source` without double-texting |
| **2** | **Justdial / referral agent forwards in WhatsApp Groups or messy text** | Direct Justdial API integration; no WhatsApp group scraping | Kit19 pulls Justdial API; AiSensy/Gallabox cannot read WA groups | Baileys reads groups (ban risk); Cloud API blocks groups | **Justdial HTTPS webhook + Gmail poller backup**; referral agents use **1:1 DM** (`LEAD: Name \| Phone \| Course`) or 2-field Google Form + regex extractor (tiny 250-tok LLM fallback only if regex fails) |
| **3** | **Same parent phone enquiring for 2 siblings or 2 courses** | Supports multiple "Applications" under 1 Contact record | Usually overwrites the single contact's `course` tag | Overwrites single conversation state | Store **`leads` (1 per phone)** + **`enquiries` child table** (or `course_interests[]` array) so a second course enquiry opens a fresh interest row without wiping the first |
| **4** | **Bulk Sheet paste burst (e.g., 500 leads pasted at once)** | Queues broadcasts with publisher throttling | Throttled campaign queue (paid tier) | Fires all at once -> hits Meta 250/day cap or LLM 429 | **Paced APScheduler outbound queue** respecting Meta's rolling 24h cap (250 unverified / 2,000 verified) + 1 msg/6s per-user limit |

---

## B. WhatsApp Meta API, Anti-Ban & Billing Edge Cases

| # | Edge Case | Enterprise (Meritto / ExtraaEdge / LeadSquared) | SMB / BSP (Kit19 / AiSensy / Gallabox) | Hermes-Only / Basic Bot | DITR Planned Mitigation |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **5** | **Meta reclassifies Utility opener (`₹0.115`) to Marketing (`₹0.8631`)** | Managed by BSP account team; billed at Marketing + markup | Auto-billed at Marketing + 2–26% BSP markup | N/A (no template support) | Keep enquiry confirmation strictly transactional (no discounts/promos); **budget worst-case Marketing rate** in cost forecasts so there are no billing surprises |
| **6** | **Crossing 1,000 free Service replies/mo (Oct 1, 2026 Meta halt rule)** | Paid BSP wallet prevents halt | Prepaid BSP wallet prevents halt (with markup) | Silently stops delivering past 1,000 if no card attached | **Attach valid payment method to Meta WABA on Day 1** + track monthly Service count in `Daily Stats` tab with Owner alert at 850 msgs |
| **7** | **Dec 31, 2026 mandatory INR billing migration (India)** | Handled by Indian BSP | Handled by Indian BSP | Easy to miss on direct USD Meta accounts | **Configure INR billing in Meta Business Manager during initial setup** before Dec 31, 2026 |
| **8** | **Follow-up or cold outreach outside 24h window (Meta Error `131047`)** | Auto-switches to approved template | Auto-switches to approved template | **FAILS** (Hermes Cloud API lacks templates; Baileys risks ban) | **Single Outbound Dispatcher** checks `now - last_user_msg_at < 23.5h`: free-form Service inside window, approved **Utility/Marketing template** outside window |
| **9** | **Meta 7-day webhook retry storm / duplicate delivery** | Handled by enterprise webhook ingestor | Handled by BSP | Apps Script/basic scripts double-reply & duplicate Sheet rows | **Verify `X-Hub-Signature-256` on raw bytes**, insert `wamid` as `UNIQUE` PK in `messages` inside `BEGIN IMMEDIATE` before returning HTTP `200` |
| **10** | **Lead replies `STOP` / `Not interested` or blocks number (Quality Rating drop)** | Auto-suppresses & logs DND | Built-in opt-out keywords | Manual unless coded | **0-token instant `DND` filter** (`stop`, `unsubscribe`, `mat bhejo`, `not interested`, `wrong number`) sets `dnd=1` permanently & halts all future outreach |
| **11** | **Unanswered Message Limit (India 2026 anti-spam rule)** | Suppresses cold non-responders via drip rules | Often over-blasts if user misconfigures campaigns | Risks temp-block on WhatsApp Business App / bridges | **Hard cap:** max 1 initial template + 1 follow-up for non-responders; auto-mark `COLD_NO_REPLY` and stop messaging |
| **12** | **Nighttime leads (e.g., 11:30 PM Justdial enquiry)** | Configurable DND hours | Configurable campaign window | Replies at 2 AM (bad UX / high block rate) | **IST Business Hours Gate (9:30 AM–8:00 PM IST):** Inbound user DMs get instant reply 24/7; **cold outbound** leads arriving after 8 PM queue for **9:35 AM IST** |

---

## C. Conversation, Hinglish AI & Token-Limit Edge Cases

| # | Edge Case | Enterprise (Meritto / ExtraaEdge / LeadSquared) | SMB / BSP (Kit19 / AiSensy / Gallabox) | Hermes-Only / Basic Bot | DITR Planned Mitigation |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **13** | **Lead sends Voice Note, Image (10+2 marksheet), PDF, or Sticker** | Mio AI / paid add-on transcribes voice; inbox shows media | Shared inbox displays media for human; bots often ignore | Hermes vision/audio burns huge tokens per media file | **0-token media router:** Stickers/reactions ignored; marksheet images/PDFs saved to Drive + flagged for counsellor; voice notes trigger polite Hinglish reply (*"Voice note mil gaya—quick reply ke liye text karein ya call schedule karein"*) or optional free Whisper transcription later |
| **14** | **Messy Romanized Delhi Hinglish & typos** (*"bpharma ki fee kitni h 12th arts se kr skte h?"*) | Good on Mio AI (expensive); weak on rigid keyword bots | Keyword bots break; ChatGPT add-on costs extra | Weak on local 4B–8B models; good on cloud LLMs | **Cerebras `qwen3-32b` / Gemini 2.5 Flash-Lite / Sarvam 105B** with explicit Hinglish mirroring rule + strict course-row grounding |
| **15** | **Fee discount, scholarship, or seat-guarantee negotiation (Hallucination Trap)** | Counsellor escalation rule | AI often hallucinates discounts unless tightly prompted | High hallucination risk if full prompt isn't locked | **Hard Truth Boundary + Deterministic Post-Check:** LLM instructed never to promise discounts or quote unverified fees; regex/guard flags discount/scholarship keywords and immediately offers `Book Counsellor Call` + tags `HOT_DISCOUNT_QUERY` |
| **16** | **Eligibility mismatch** (e.g., 10+2 Arts student asking for D Pharma/Nursing) | ExtraaEdge pre-filters eligibility before call | Usually misses and wastes counsellor call time | Depends on prompt | **0-token SQLite eligibility check** before booking: gently informs student of PCB/PCM requirement and auto-suggests eligible DITR alternatives (e.g., Distance BA/BBA/B.Com, Law, Education) |
| **17** | **Free-tier LLM 429 / outage / Groq Dec 14 cliff** | N/A (enterprise paid) | Paid add-on credits | Hermes stops turn until window resets | **LiteLLM 4-tier failover** (`Cerebras Free -> OpenRouter :free -> NVIDIA NIM -> Paid Gemini Flash-Lite`) + **0-token graceful fallback** (*"Counsellor call book karne ke liye slot chunein"*) |
| **18** | **Concurrent burst (10 students messaging at once after an ad/Justdial drop)** | Cloud auto-scaling | Cloud auto-scaling | Local CPU LLM queues 30–60s; Apps Script `LockService` times out | **Async FastAPI + single-writer SQLite queue + parallel cloud LLM API** handles 10+ simultaneous chats in <2s |
| **19** | **Student PII privacy (India DPDP Act)** | Enterprise DPA / Indian servers | Indian BSP DPA | Free-tier AI Studio trains on raw prompts if PII included | **Strip student name & `+91` phone** before any free-tier LLM call; use **Cerebras Free** (no training) or **Paid Gemini Flash-Lite** (₹20–₹132/mo, no training) for Phase 2 |

---

## D. Owner Control, Security & Human Handoff Edge Cases

| # | Edge Case | Enterprise (Meritto / ExtraaEdge / LeadSquared) | SMB / BSP (Kit19 / AiSensy / Gallabox) | Hermes-Only / Basic Bot | DITR Planned Mitigation |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **20** | **Owner alert cost creep** (2 Owner numbers receiving 20+ alerts/day) | In-app push / email alerts | Paid WhatsApp notifications | Burns Utility templates if >24h idle | **24h Window Trick:** Owners send `/stats` once daily -> all `CALL_SCHEDULED` & `HOT` alerts stay in the **free 1,000/mo Service tier**; auto-fallback to Utility template only if >24h elapsed |
| **21** | **Accidental or unauthorized fee/plan edit via WhatsApp** | Role-based web admin panel + audit log | Role-based web dashboard | Prompt injection or typo can corrupt memory | **Strict E.164 sender allowlist** (only 2 Owner numbers) + **2-step `CONFIRM <4-digit-code>`** + `audit_log` with `/rollback` command |
| **22** | **Human counsellor steps in mid-chat (Bot vs. Human collision)** | Shared inbox auto-pauses bot on agent reply | Shared inbox auto-pauses bot | Bot keeps replying over the human! | **`human_takeover` flag per lead:** Owners text `/pause <phone>` (or toggle checkbox in Google Sheet) to silence the bot for that lead; auto-resumes only on `/resume <phone>` |
| **23** | **Booked counsellor call is missed / lead requests reschedule** | Counsellor logs call disposition in CRM | Manual follow-up | Lost in chat history | **30-min pre-call Utility reminder** with 1-tap `Confirm` / `Reschedule` buttons; if Owner marks `NO_SHOW` in Sheet, bot sends 1 polite reschedule prompt |

---

## E. Storage, Hosting & Phase 2 Fee ERP Edge Cases

| # | Edge Case | Enterprise (Meritto / FastFee / Collexo) | SMB / BSP (Kit19 / AiSensy) | Hermes-Only / Basic Bot | DITR Planned Mitigation |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **24** | **SQLite `SQLITE_BUSY` or Drive live-sync corruption** | Managed Postgres/MySQL | Managed cloud DB | Live-syncing raw `.db` to Drive corrupts WAL files | **SQLite WAL + single-writer asyncio queue**; never sync raw `.db`—run Python `sqlite3.Connection.backup()` every 6h and upload `.tar.gz` to Drive |
| **25** | **Server reboot, Delhi power cut, or broadband drop** | 99.9% cloud SLA | 99.9% cloud SLA | In-memory cron jobs vanish on restart | **APScheduler `SQLAlchemyJobStore`** (persists scheduled follow-ups/fee reminders in SQLite with misfire grace time) + **APC 600VA UPS** (Mini PC + router) OR **Contabo/Hostinger VPS** |
| **26** | **Phase 2 partial installments, discounts, exam fees & double-reminding** | Full relational fee ledger (FastFee / Collexo / Frappe Education) | Kit19 invoicing bolted on; AiSensy has no fee ledger | Flat Sheet rows break on partial payments | **Relational `students` + `fee_installments` tables** (modeled on `frappe/education` & `College-ERP`): tracks `amount_due`, `amount_paid`, `discount`, `exam_fee`, `reminder_stage` (`D-3`, `D+3`, `D+7`, `D+15`), and `last_reminded_at` so no student is ever double-pinged |

---

## Summary: Gaps Closed Before Writing a Single Line of Code

By comparing against Meritto, ExtraaEdge, LeadSquared, Kit19, AiSensy, Gallabox, FastFee, and Hermes-only setups, **6 high-impact features were added to our plan that naive WhatsApp bots miss**:
1. **`enquiries` child tracking** (handles 1 parent phone enquiring for 2 courses/siblings).
2. **`human_takeover` pause/resume flag** (prevents bot-vs-counsellor reply collisions).
3. **0-token media & voice-note router** (stops vision/audio token blowups while saving marksheets to Drive).
4. **IST business-hours outbound queue + 1-nudge non-responder cap** (protects against India's 2026 Unanswered Message Limit & WABA Quality drops).
5. **Pre-call confirmation/reschedule buttons** (cuts counsellor no-shows).
6. **Mandatory Meta payment method + Dec 31, 2026 INR billing + zero-PII prompt stripping** (prevents sudden service cutoffs and DPDP privacy issues).
