---
tags:
  - ditr
  - students
---

# 03 - Students Data & Entries

## Student Record Schema (Initial Signals from `ditrindia.com`)

- **Academic Scope:** Student enrolled across 8 verticals (Nursing, Paramedical, Pharmacy, Distance UG/PG, Law, Education, IT/CS, Management/Engineering) and mapped to an affiliated university (e.g., Mewar University, NIMS University Jaipur, JRNRV University, SHUATS, ICE, IME).
- **Admission Session:** Current active intake is `2026-27` (first-come, first-served; direct admission for distance programs).
- **Documents Mentioned on Site:** 10+2 mark sheet / graduation degree (for PG), valid ID proof, D.Pharm certificate (for B.Pharm lateral entry).
- **Existing Student Portal:** Header has `Student Login` (backend system TBD).
- Full field schema: Status: TBD

## Entry Types & Workflows

- Enrollment entries: TBD
- Attendance / batch / course / university registration updates: TBD
- Document verification & collection: TBD

## Data Validation & Deduplication

- Eligibility checks vary by course (e.g., D/B Pharma requires 10+2 PCB/PCM, min age 17; Distance BA requires any 10+2 pass-out, no entrance exam; JBT requires 10+2 with 45%+).
- Deduplication rules: Status: TBD
