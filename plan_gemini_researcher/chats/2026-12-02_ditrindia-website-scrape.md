---
tags:
  - ditr
  - chat-log
  - website-scrape
---

# 2026-12-02 - DITR India Website Scrape

**Date:** 2026-12-02  
**Participants:** User, Gemini  
**Topic:** Scrape `https://ditrindia.com` and ingest institutional profile, courses, affiliations, portals, and contact channels into the Obsidian brain.

## New Data and Facts Shared

- **Source URL:** `https://ditrindia.com` (plus `/contact-us/`, `/affliation/`, `/apply-for-admission/`, `/courses/`, `/user-login/`, and course/blog pages).
- **Entity:** Delhi Institute of Technology & Research (DITR), governed by Aryans Educational & Welfare Society (AEWS, Reg. No. `45332(M)`), ISO 9001:2008 certified, located at D-70, School Block, Nathu Colony, Nand Nagri / Shahdara, Delhi-110093.
- **Contacts:** Landline `011-40740817`; Mobiles `09883838324` (primary), `09883838325`, `09883838326`, `09883838329`; Emails `ditrdelhi@gmail.com`, `info@ditrindia.com`, `admission@ditrindia.com`.
- **Lead & Action Channels:** Website `Enquiry Now`, `Apply Online`, `Make Payment`, `WhatsApp us` floating widget, and newsletter signup.
- **Existing Portals:** Header links for `Center Login`, `Student Login`, and `Webmail Login` (WordPress site; `/user-login/` currently shows broken shortcode `[wp_event_login]`).
- **Affiliations:** Mewar University, NIMS University Jaipur, Janardan Rai Nagar Rajasthan Vidyapeeth University, Sam Higginbottom Institute of Technology, ICE (India), IME, and National Center for Internship and Studies.
- **Courses:** 8 verticals spanning Nursing, Paramedical (Diploma/UG/PG), Pharmacy (D/B Pharma), Distance UG/PG, Law, Education (B.Ed/JBT/D.El.Ed), IT & CS, and Management/Engineering/Design.
- **Public Fee Data:** Distance BA listed at Rs. 10,000/year + Rs. 2,000/year exam fee. Most other courses do not publish fixed fees publicly.

## Decisions Made

- Created dedicated `brain/00_DITR_Profile_and_Courses.md` as the master reference for DITR's catalog, contacts, and affiliations.

## Changes Applied

- Created `brain/00_DITR_Profile_and_Courses.md`.
- Updated `brain/02_Leads.md`, `brain/03_Students.md`, `brain/04_Fees.md`, `brain/06_Decisions_and_Open_Questions.md`, `00_CONTEXT.md`, and `chats/00_Chat_Index.md`.

## Open Questions and Next Steps

- Clarify what backend powers `Center Login`, `Student Login`, and `Make Payment` (third-party ERP, Razorpay/PayU, or separate portal).
- Confirm whether DITR handles franchise/center leads in addition to direct student leads.
- Get internal fee structure, current lead/student sheets, and Hermes agent workflow requirements.
