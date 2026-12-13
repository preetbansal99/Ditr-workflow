---
tags:
  - ditr
  - plans
  - meta-ads
  - whatsapp-cloud-api
  - hitl
  - master-plan
---

# 03 - DITR Meta Ads (Rs. 200/Day) + CTWA + Human-in-the-Loop Master Plan

**Last Updated:** 2026-12-13  
**Current Baseline:** Rs. 200/day Meta Ads (Rs. 6,000/month) -> 10-15 leads/day (300-450/month)  
**Target Scale:** 100-200 leads/day (3,000-6,000/month) once conversion ROI is proven  
**Hosting Options:** Owned 8 GB RAM / 256 GB SSD Mini PC (Ubuntu 24.04 + mini-UPS) OR DigitalOcean Bangalore Droplet (~Rs. 554/mo) OR Cloudflare Workers + D1 (Rs. 0/mo)

## 1. Final Winning Architecture

Synthesized from 30 specialist agents (Hermes-only Baileys audit, 10-stack implementation debate, and 10-track Rs. 200/day Meta Ads and alternatives audit):

1. **Meta Ads (Rs. 200/day, 1 Campaign -> 1 Ad Set):** Click-to-WhatsApp (CTWA) ads with Audience Network unchecked, 3-5 course Reels (15-45s) stating Delhi campus location, 12th/Grad eligibility, and fee band, plus a pre-filled WhatsApp opener asking Course and Qualification.
2. **1 Direct Meta Cloud API INR Number:** Unlocks Meta's Free Entry-Point (FEP) window (72h safe floor, up to 7 days) where all replies and approved templates cost Rs. 0.
3. **Single-Process Python FastAPI + SQLite FTS5/WAL (~200 MB RAM):**
   - Verifies Meta HMAC signature, deduplicates `wamid` in SQLite WAL (`busy_timeout=5000`), returns HTTP 200 in under 20 ms, and runs DeepSeek-V4.1-Flash asynchronously with a 5-second per-sender text debounce.
   - Zero-tool LLM design: Python injects only that sender's `+91` lead row + top-3 FTS5 course rows; DeepSeek returns strict JSON (`reply_text`, `tier`: `HOT` | `WARM` | `NEEDS_HUMAN` | `COLD`, `reason`).
   - Sends Course Brochure PDF + Fee Band + Delhi Google Maps pin + triggers a **Static 2-Screen Meta Native WhatsApp Flow** (35%-55% completion vs. 8%-18% for external links; zero booking web server or RSA encryption needed at 10-15 leads/day).
4. **Human Reviewer (10-15 min, 2x/day) on Telegram:** Receives `NEEDS_HUMAN` (marksheets, fee discounts, edge cases) and `HOT` cards with 1-tap inline buttons (`Approve HOT`, `Reply via Bot`, `Pause/Resume AI`, `Admitted`, `Mark COLD`). Upgrade to a tiny HTMX `/admin` tab inside FastAPI before hitting 50+ leads/day.
5. **Marketing Team (Own Regular SIMs) on Protected Google Sheet (`HOT_CALL_QUEUE`):** One-way 30-second sync from SQLite to locked Sheet columns (only `Call Outcome` and `Notes` editable). Counselors dial only 2-3 verified `HOT` leads/day using clickable `tel:` / `wa.me/` links while SQLite sets `human_took_over = 1` so the AI never talks over them.
6. **Real-Time Meta Conversions API (CAPI):** Fires `LeadSubmitted` (after 2 quick qualifiers, 50+/wk to exit Learning Phase) to a WABA Messaging Dataset, plus `QualifiedLead` on Reviewer approval and `Purchase` on admission (with `ctwa_clid` + SHA-256 phone fallback and strict 7-day TTL).

## 2. Verified Monthly Cost Math (India Oct-Dec 2026 Rates)

Meta Oct 1, 2026 India direct Cloud API rates (pre-GST / incl. 18% GST):
- **Service (free-form AI/human):** First 1,000/mo Rs. 0, then Rs. 0.1150 (Rs. 0.1357 incl. GST)
- **Utility Template:** Rs. 0.1150 (Rs. 0.1357 incl. GST)
- **Marketing Template:** Rs. 0.8631 (Rs. 1.0185 incl. GST)
- **Inside CTWA Free Entry-Point (FEP) Window:** Rs. 0 for all replies and templates

| Cost Component | Starter (15 Leads/Day = 450/mo) | Scale (150 Leads/Day = 4,500/mo) |
| :--- | :--- | :--- |
| **Meta Cloud API (CTWA inside FEP)** | **Rs. 0** (Rs. 92 if 20% post-FEP template) | **Rs. 0** (Rs. 917 if 20% post-FEP template) |
| **Meta Cloud API (Instant Form Comparison)** | Rs. 298 (Utility) - Rs. 854 (Marketing) | Rs. 4,201 (Utility) - Rs. 9,762 (Marketing) |
| **DeepSeek-V4.1-Flash (cached JSON)** | **Rs. 15 - Rs. 35** | **Rs. 200 - Rs. 500** |
| **Hosting (Mini PC / CF Workers / DO BLR)** | **Rs. 0** (CF/Mini PC) or **Rs. 554** (DO BLR) | **Rs. 0** (Mini PC+UPS) or **Rs. 554-1,100** |
| **Telegram Reviewer + Google Sheets** | **Rs. 0** | **Rs. 0** |
| **Total Monthly Automation Cost (CTWA)** | **Rs. 15 - Rs. 125/mo** (+Rs. 554 if DO VPS) | **Rs. 200 - Rs. 1,417/mo** |

## 3. Urgent Week-1 Setup & Red-Team Checklist

### Critical Deadline: INR WABA Before December 31, 2026
Meta stops delivering messages from non-INR Indian WABAs on January 1, 2027, and USD WABAs cannot be converted in place.
- [ ] Create WABA in **INR billing** from Day 1 in Meta Billing Hub.
- [ ] Match the exact legal name and address from DITR's GST (REG-06) / Udyam / Trust certificate + bank statement, and display both legal name and brand name in `ditrindia.com` header and footer.
- [ ] Use a dedicated `+91` number (not active on WhatsApp Business App; skip Coexistence due to BSP requirement and 14-day phone-inactivity disconnect).

### Week-1 Anti-Failure Guardrails
- [ ] Uncheck Audience Network in manual ad placements; filter single-word "Hi" messages with a 0-token static quick reply before calling DeepSeek.
- [ ] Reply within 30 seconds to open the CTWA FEP window; track `last_user_msg_at` in SQLite and switch to an approved Utility template after Hour 24 to prevent error `131047`.
- [ ] Provision a WABA Messaging Dataset (not Website Pixel); store both `ctwa_clid` and SHA-256 hashed phone; enforce `UNIQUE(lead_id, event_name)` in SQLite.
- [ ] Lock `human_took_over = 1` whenever a counselor claims a lead so the AI stays silent if the student replies back to the AI number.

## 4. Hinglish Day 0-7 Cadence & Target ROI

- **Day 0 (0-5 sec, Free Window):** Hinglish greeting -> lock course & 12th/Grad status -> send Brochure PDF + Fee Band + Maps pin + trigger Static 2-Screen WhatsApp Flow.
- **Day 0 (+2 hrs if silent, Free Window):** Short nudge offering a 5-min counselor call for student and parents.
- **Day 1 (18-22 hrs, Free Window):** 45-sec Delhi campus tour video + Maps pin; Morning (11 AM-1 PM) vs. Evening (4 PM-6 PM) call slot.
- **Day 3 (68-70 hrs, Before Hour-72 Safe Floor, Utility Template = Rs. 0 in FEP):** Weekly counseling/scholarship slot check-in (`Reply CALL`).
- **Day 7 (Approved Template with Clean Exit):** `1. Haan, call me | 2. Brochure dobara bhejo | 3. Abhi nahi / Stop`.

**Target Funnel at 15 Leads/Day (450/mo on Rs. 6,000/mo Ad Spend):**
- 65% WhatsApp engaged (293) -> 10%-15% `HOT` (**45-68/mo**, ~2-3/day for counselors) -> 55%-65% booked calls (27-44) -> **5%-8% conversion = 22-36 admissions/month** (**Rs. 167-Rs. 267 CAC**).

## 5. Complementary Rs. 0 Channels to Layer Alongside Meta Ads

- **Google Business Profile (Rs. 0):** List all 8 course verticals, post weekly updates, and target 5 new student/parent reviews/week.
- **WhatsApp Student & Counselor Referrals (Rs. 0 upfront):** Pay Rs. 2,000-Rs. 4,000 strictly on confirmed admission.
- **Skip for now:** Paid Justdial/Sulekha ECS lock-ins (shared with 5-8 rivals) and Shiksha/CollegeDunia MoUs (Rs. 50k+/mo). Test Google Search Ads at Rs. 300/day on 1-2 hero courses only once extra budget is ready.
