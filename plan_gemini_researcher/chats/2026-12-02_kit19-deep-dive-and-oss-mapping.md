---
tags:
  - ditr
  - chat-log
  - kit19
  - reverse-engineering
---

# 2026-12-02 - Kit19 Deep Dive & Open-Source Mapping

**Date:** 2026-12-02  
**Participants:** User, Gemini  
**Topic:** Extract complete brand, product, pricing, API, and review intelligence for `kit19.com` and map every Kit19 capability to free reverse-engineered open-source repos + Hermes.

## New Data and Facts Shared

- **Brand:** Kit19 (`kit19.com`, `v3.kit19.com`, `kit19.co.in`), built by **Pel Softlabs Pvt. Ltd.** (Vikaspuri, New Delhi; ~11+ years; sibling product Kitever).
- **Modules:** 43+ modules spanning CRM & Lead Capture, Official WhatsApp Business API, AI WhatsApp/Web Chatbots, AI Voice Calling Agents, UBC (WhatsApp + RCS + Bulk SMS + Email + Voice OBD with fallback routing), Cloud Telephony/IVR, Quotations/Invoicing, Short URLs, Landing Pages, Service Desk Ticketing, Field Force Tracking, and REST API/Webhooks.
- **Pricing:** 10-14 day free trial; entry listings from Rs. 2,995 excl. GST ($167/yr Starter); Commercial Silver Rs. 59,500 + GST/yr and Gold Rs. 99,500 + GST/yr (unlimited CRM users); UBC top-ups Rs. 30k-1L; Voice OBD Rs. 0.30/30s to Rs. 1.00/60s.
- **Reviews:** Praised for all-in-one breadth and SMB price; criticized on G2/Justdial for disconnected modules, slow setup, and uneven call-center analytics.

## Decisions Made

- Mapped all 7 Kit19 capability areas directly onto free open-source equivalents (`epifive/whatsapp-crm`, `devlikeapro/waha`, `chatwoot/chatwoot`, `frappe/education`, `imran-0808/College-ERP-Management-System`, `Lakshit-Gupta/fee-management-system`, plus Hermes).

## Changes Applied

- Created `brain/10_Kit19_Breakdown_and_OSS_Mapping.md` and `chats/2026-12-02_kit19-deep-dive-and-oss-mapping.md`.
- Updated `chats/00_Chat_Index.md` and `00_CONTEXT.md`.

## Open Questions and Next Steps

- Decide which Kit19-style capabilities (e.g., number masking, short-link click tracking, fallback reminders, or IVR missed-call capture) we want in DITR's Phase 1 vs Phase 2 blueprint.
