---
tags:
  - ditr
  - kit19
  - competitors
  - reverse-engineering
---

# 10 - Kit19 Full Brand & Feature Breakdown + Open-Source Mapping

**Researched:** 2026-12-02  
**Website:** `https://kit19.com` / `https://v3.kit19.com` / `https://kit19.co.in`  
**Parent Company:** **Pel Softlabs Pvt. Ltd.** (Vikaspuri, New Delhi; ~11+ years in business; sibling product: `Kitever`).  
**Contacts:** `+91 991 002 5145`, `+91-7429494950`, WhatsApp `7011565597`, `info@kit19.com`, `support@kit19.com`.  
**Apps:** Web portal (`v3.kit19.com`, ASP.NET `.aspx` + CRM SSO), Android (`com.app.kit19App`), iOS.

## 1. Complete Kit19 Service & Module Inventory (43+ Modules)

1. **CRM & Lead Management:** Auto lead capture (websites, landing pages, Facebook Ads, portals, missed calls, WhatsApp), custom fields, lead enrichment, AI lead scoring, auto-assignment, hidden fields / number masking for staff, drag-and-drop sales pipeline, activity timeline.
2. **AI Bots & Chatbots:** 24x7 AI WhatsApp Bot, AI Website Chatbot, and AI Voice Calling Agents (lead qualification, brochure FAQ replies, appointment/demo booking, score updates, ticket raising, live quote generation).
3. **Omnichannel Messaging (UBC — Unified Broadcasting & Communication):**
   - Official WhatsApp Business API (broadcasts, auto-replies, drip journeys, follow-ups)
   - RCS Messaging
   - Bulk SMS (Transactional, Promotional, OTP)
   - Automated Email Marketing (drip campaigns, open/click tracking)
   - Fallback routing across WhatsApp -> RCS -> SMS -> Email -> Voice.
4. **Cloud Telephony & IVR:** Virtual call routing, IVR menus, click-to-call, call recording, missed-call lead capture, Voice OBD (Outbound Dialer) campaigns.
5. **Sales, Quotations & Invoicing:** Automated follow-ups, reminders, quotations, proposals, invoicing, payment tracking, short URL click-tracking, landing page/microsite builder.
6. **Service Desk & Field Force:** Ticketing with SLAs and escalations, field team attendance, meetings, tasks, and visit tracking.
7. **APIs & Webhooks:** REST API + real-time portal webhooks + 400+ automation triggers.

## 2. Kit19 Pricing Signals (2026)

- **Free Trial:** 10-day / 14-day free trial (no permanent free tier).
- **Entry / Marketplace Listings:** From **Rs. 2,995** excl. GST on Techjockey (Starter listed at **USD 167/yr** on SoftwareSuggest; add-on packs for Email Rs. 4,500 / Bulk SMS Rs. 12,850).
- **Commercial Annual CRM Plans (with Unlimited Users, data-capped):**
  - **Silver:** **Rs. 59,500 + GST/year**
  - **Gold:** **Rs. 99,500 + GST/year** (no data capping)
  - **UBC / Messaging Top-ups:** Rs. 30,000 / Rs. 50,000 (+5%) / Rs. 1,00,000 (+10%); Voice OBD ~Rs. 0.30/30s (normal) or Rs. 1.00/60s (personalized); SMS packs from Rs. 315/1,000 SMS; Email from Rs. 180/1,000 emails; Storage Rs. 5/GB.

## 3. Public Reviews & Known Pain Points

- **Ratings:** ~4.0/5 on Justdial (439 ratings), ~4.2/5 on Techjockey, mixed on G2 (1.5/5 to 4.5/5).
- **Strengths:** Low entry price for an all-in-one suite, responsive onboarding/support for SMBs, wide module coverage.
- **Common Complaints:** Modules feel disconnected / bolted together ("launched hastily"), steep setup curve (one user cited 3 months), weak call-center analytical dashboards, and mixed after-sales complaints on Justdial.

## 4. Mapping Kit19 Modules -> Open-Source Repos + Hermes (Free Stack)

| Kit19 Capability | Free Open-Source Equivalent to Reverse-Engineer |
| :--- | :--- |
| WhatsApp API + Bot + Flows + Pacing | `epifive/whatsapp-crm` + `devlikeapro/waha` (`whatsmeow`) + Hermes Agent |
| Omnichannel Inbox (WhatsApp/Web/Email) | `chatwoot/chatwoot` (with Captain AI / Hermes webhook) |
| Lead Capture + Number Masking + Pipeline | `epifive/whatsapp-crm` / `ArnasDon/wacrm` + local SQLite + Google Sheets |
| Short URLs, Webhooks, 400+ Triggers | Hermes background worker + `n8n` (self-hosted) or Python FastAPI |
| Quotations, Invoices, Fee Tracking | `frappe/education` / `imran-0808/College-ERP-Management-System` |
| Scheduled Due Reminders (WhatsApp/SMS) | `Lakshit-Gupta/fee-management-system` logic adapted to WhatsApp |
| Cloud Telephony / IVR / Voice OBD | Exotel / Twilio / Asterisk + FreeSWITCH (only pay telecom minutes) |
