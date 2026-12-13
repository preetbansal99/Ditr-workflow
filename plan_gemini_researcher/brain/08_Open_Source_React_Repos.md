---
tags:
  - ditr
  - github
  - react
  - open-source
---

# 08 - Free Open-Source React Repositories (GitHub Review)

**Researched:** 2026-12-02  
**Scope:** Free open-source React / Next.js projects on GitHub covering WhatsApp Lead CRMs (Phase 1) and College Student/Fee ERPs (Phase 2).

## A. WhatsApp Lead CRM & AI Agent Repos (React / Next.js)

### 1. `epifive/whatsapp-crm`
- **URL:** `https://github.com/epifive/whatsapp-crm`
- **Stack:** Next.js 16, React 19, Prisma, PostgreSQL
- **Services & Features Listed:**
  - Dual WhatsApp connection per number: Official Meta Cloud API OR QR-code (Baileys) with built-in warm-up, pacing, and daily limits (includes explicit ban-risk warning for QR mode).
  - Real-time shared team inbox: assignment, internal notes, tags, quick replies, media, read receipts, typing indicators, 24-hour window handling, approved templates.
  - CRM & deals pipeline: contacts with custom fields, CSV import/export, segments, consent tracking, drag-and-drop deals pipeline, tasks with reminders, contact timeline.
  - Campaigns: Meta templates (sync, create, submit) or spintax text on QR numbers, scheduling, throttled sending, live delivery reports.
  - Chatbot flow builder + AI assistant: keyword/first-message/campaign-reply triggers, menus, validated questions, conditions, delays, webhooks, AI replies.

### 2. `ArnasDon/wacrm` (MIT License)
- **URL:** `https://github.com/ArnasDon/wacrm`
- **Stack:** Next.js 16 (App Router), React 19, TypeScript, Tailwind v4, **Supabase** (Postgres + Auth + Storage + RLS), Official Meta Cloud API
- **Services & Features Listed:**
  - Fork-and-brand self-hostable WhatsApp CRM template (deploys on Vercel, Railway, Hostinger, or VPS).
  - Shared team inbox, contact directory, sales pipelines, broadcasts, and no-code automations.
  - Multi-WABA (multiple WhatsApp Business Accounts) support on one deployment.
  - Native Supabase backend (aligns well if DITR uses Supabase alongside Hermes).

## B. College Student & Fee Management ERP Repos (React / Next.js)

### 3. `imran-0808/College-ERP-Management-System`
- **URL:** `https://github.com/imran-0808/College-ERP-Management-System`
- **Stack:** React.js, Node.js, Express, MongoDB (MERN)
- **Services & Features Listed:**
  - Accounting-safe Fee ERP flow (`Assign Fees -> Receive Payment -> Mark Paid`), discounts/scholarships, late-fee fine calculation, paid vs pending tracking, and **Invoice PDF generation**.
  - Role-based dashboards (Admin, Teacher, Student, Parent).
  - Student records (class/roll-number organized), teacher management, attendance percentage auto-calculation, and notices/events.

### 4. `Lakshit-Gupta/fee-management-system`
- **URL:** `https://github.com/Lakshit-Gupta/fee-management-system`
- **Stack:** React.js admin frontend, Node.js/Express, AWS Lambda, DynamoDB (plus SQL reference schema), Fast2SMS
- **Services & Features Listed:**
  - Built for an Indian institute (`admin.aiict.in`).
  - Automated scheduled fee reminders (`Due Tomorrow`, `Due in 3 Days`, etc.) with customizable templates and delivery tracking logs.
  - Student fee schedule tracking, payment recording, and secure admin dashboard.

### 5. `akshayshendurkar55-dot/education-erp-system`
- **URL:** `https://github.com/akshayshendurkar55-dot/education-erp-system`
- **Stack:** Next.js (App Router, React 19, TypeScript), Express 5, PostgreSQL
- **Services & Features Listed:**
  - Relational College MIS covering student records, faculty directories, courses/curriculum, exam schedules, and fee collections.

### 6. `abdulakhatov-tech/school-management-erp-client`
- **URL:** `https://github.com/abdulakhatov-tech/school-management-erp-client`
- **Stack:** React.js, TypeScript, Vite, ShadCN UI, Tailwind, Redux Toolkit, TanStack Query
- **Services & Features Listed:**
  - Multi-role dashboards (Admin, Teacher, Student, Parent), student info system, attendance/scheduling, communication portal with notifications, and **responsive PWA design** for mobile use.

## Recommended Reuse Strategy for DITR

- **Fastest Phase 1 Web UI + WhatsApp CRM:** Fork `epifive/whatsapp-crm` (if you want both Cloud API + QR warm-up + AI flow builder out of the box) OR `ArnasDon/wacrm` (if you want clean MIT-licensed Next.js + Supabase + Official Cloud API), then wire Hermes agents as the brain/webhook backend.
- **Best Phase 2 Fee Logic Reference:** Adopt the accounting-safe ledger + PDF invoice flow from `imran-0808/College-ERP-Management-System` and the `Due in 3 Days / Due Tomorrow` reminder schedule from `Lakshit-Gupta/fee-management-system`.
