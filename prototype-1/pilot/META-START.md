# DITR's first Meta campaign

**Start with one course, one Leads campaign, one ad set, one ad and one Instant Form.** DITR controls the Page and gets the enquiries. No agency link, website pixel or WhatsApp number is needed to practise.

**Do now:** [run the fictional test](#rehearse-in-ditr-flow-no-meta-account-needed). **Do not launch yet.** This prototype cannot run ads, receive live leads or contact students. The local database contains sample records. Keep real exports, contact details and access tokens out of this demo, ChatGPT and Git.

## Prepare your account

1. Open [Meta Business Suite](https://business.facebook.com/) with your own login. Turn on two-factor authentication. Under **Settings**, select or create DITR's business portfolio. Check the owner and your access for **Pages**, **Ad accounts** and, if used, **Instagram accounts**. Record the portfolio, Page and ad account IDs privately.
2. Use assets DITR owns. If only Click Catcher owns the ad account, prepare a new DITR account instead of trying to claim theirs. A shared lead link or [partner access](https://developers.facebook.com/docs/business-management-apis/business-asset-management/guides/business-to-business/) is not ownership. Leave existing campaigns and access unchanged.
3. Check that you can read leads for the **correct Page** in **Leads Center**. If not, review **Leads Access** under business settings. [Leads belong to the Page](https://developers.facebook.com/docs/marketing-api/guides/lead-ads/), and [lead access can be restricted separately](https://developers.facebook.com/docs/marketing-api/guides/lead-ads/retrieving/).
4. For a new Indian account, check **INR** and **Asia/Kolkata** before confirming. Check the [ad account and billing details](https://en-gb.facebook.com/business/tools/ads-manager/get-started) yourself. Don't change a live account's settings to match the demo.

## Prepare the draft in Ads Manager

Open [Ads Manager](https://adsmanager.facebook.com/), verify the account ID, then **Create → Leads**. Labels can vary. Keep the campaign unpublished.

| Level | First setup |
| --- | --- |
| Campaign | Name: `DITR · [course] · [area] · Form 01`. Use the Leads objective, not Traffic. Review any required category declarations. |
| Ad set | Choose **Instant forms** only, the DITR Page and **Maximise number of leads**. Don't choose conversion leads: there is no feedback from the CRM yet. Select the actual service area, adults aged 18+ and automatic placements. Check any minimum age as a control, not just a suggestion. |
| Budget | Use **one** budget, at campaign or ad-set level. Set explicit start and end dates. If Meta's minimum exceeds your limit, stop rather than increasing it. |
| Ad | Select DITR's identity, one original image you have rights to and **Learn more**. Check the mobile feed and vertical previews for cropped text. Attach only the form below. |

**₹200/day is your current reference across campaigns, not approval to spend another ₹200.** If you decide on a seven-day pilot, a ₹1,400 lifetime budget limits total ad spend, not each day. With a constant ₹200 daily budget, [Meta allows daily fluctuations](https://en-gb.facebook.com/business/m/small-business/am-advertiser-success-center/ad-creation/budget-and-schedule) up to ₹350 on a day and ₹1,400 over a week. Check taxes and charges separately. Neither option guarantees a ₹200 ceiling each day.

### Ready-to-edit ad

> **Interested in [course name] at DITR?**
>
> Get the syllabus, current fees and next batch timings by email. Leave your details and tell us what you’d like to know first.
>
> **Headline:** Get the [course name] details
>
> **Button:** Learn more

Replace all brackets. Verify the course facts and arrange a monitored DITR email inbox before promising a reply. No guaranteed outcomes, made-up discounts or student photos without permission.

### Build the form

1. At the ad, choose **Create form → Higher intent** if offered. This [adds a review step](https://developers.facebook.com/docs/marketing-api/guides/lead-ads/create/). Name it `DITR · [course] · v1`. Record which form ID maps to which course. Use a separate form per course.
2. Ask for the adult enquirer's name and email. Optional choice: “What would you like first?” → syllabus / fees / batch timings. For younger learners, ask a parent or guardian to enquire. Don't ask for IDs, receipts, marks or children's details.
3. Use a clear notice: “DITR will use your email to answer this course enquiry.” Link DITR's [privacy policy](https://developers.facebook.com/docs/graph-api/reference/page/leadgen_forms/), not the dashboard. Check the link signed out. Review the terms shown by Meta. If the policy, lawful follow-up process or monitored inbox is missing, stay in draft.
4. End with “Thanks. Your enquiry has been received.” Leave WhatsApp out for now. Later, ask separately and optionally whether DITR may WhatsApp them about this course. Save the wording, answer, source and time. A phone field, an email request or a form submission is **not** WhatsApp permission.

## Rehearse in DITR Flow (no Meta account needed)

From the repository root, [start the local dashboard](../README.md#run-from-the-repo-root), then run in a second terminal:

```sh
python3 prototype-1/pilot/meta_intake.py prototype-1/pilot/examples/meta-synthetic.csv \
  --form-id 501 --course 'Course A'
```

1. Copy the output, including headings. Open **Leads → + Add or import → Import a sample CSV**. Replace the sample and select **Preview import**. All three rows should be blocked from contact. **Discard preview**.
2. For the [fictional sample](examples/meta-synthetic.csv) only, repeat the command with these extra arguments: `--consent-column ditr_whatsapp_consent --allow-value YES --opt-out-value NO`. Preview the new output. In a fresh demo, expect one allowed, one unknown and one opted out. Choose **Confirm import**. Blocked leads still count as enquiries. Repeat the import: no new leads should appear.
3. Under **Ads → Manage ads & spend → Record a daily report**, use campaign `c:8001`, day `2026-12-11`, amount `180` and **Add report**. Check that campaign row, not the seeded totals: **3 leads, ₹60 per lead**. No payment or message occurs.

### Exact handoff

The converter accepts a specific sample format, not every Meta export. Use one form per batch, at most 100 rows and 2 MB, comma or tab separated, UTF-8 or UTF-16 with BOM. Treat identifiers as text to preserve leading zeros. Never guess missing campaign IDs.

| Input heading | DITR field |
| --- | --- |
| `id` **or** `lead_id` | `external_id` with `l:` prefix. Together with `source=meta` this identifies one submission, not necessarily one person. |
| `created_time` | ISO timestamp with offset → `received_on`, date in IST. |
| `campaign_id` | `campaign_id` with `c:` prefix. Use the same ID in the spend report. |
| `form_id` | Must match `--form-id`; `--course` supplies the fictional course label. |
| Optional reviewed `ditr_whatsapp_consent` | Without explicit mapping, `permission=unknown`. In the example only: YES → allowed, NO → opted_out, blank → unknown. |

Output: `source,external_id,name,course,permission,received_on,campaign_id`. The script generates a learner label, drops contact fields and writes nothing to the database. IDs can still identify records. Don't upload a live file. For a future approved import, keep opted-out contacts suppressed across duplicate submissions, even when the lead ID changes.

## Before any live switch

1. **Test the Page separately.** Once you approve creating the form and it is selectable, check existing integrations won't auto-contact anyone. Use [Meta's testing tool](https://developers.facebook.com/tools/lead-ads-testing) with the correct Page, form and fictional answers. Verify retrieval on the Meta side. [Test leads are organic](https://developers.facebook.com/docs/marketing-api/guides/lead-ads/testing-troubleshooting/), so they do not prove paid attribution. Never add a made-up campaign ID to one.
2. **Prove the handoff.** Compare the actual export headings in Business Suite's Leads Center with the table above. When fields differ, build a fictional example with the same headings and test that first. Before using real records, provide an owner-only production store without seeds, retention and deletion rules, consent evidence and a tested backup. No automatic sync is enabled here.
3. **Avoid double spend.** Obtain the [authorised handover](../../plan_chatgpt/09-click-catcher-cutover.md), including a final lead export, opt-outs and spend report. Agree on one budget and a switch time. Keep the new campaign unpublished until you confirm the old spend has stopped and approve the new amount and dates. Only then review and publish the new campaign yourself. Don't revoke agency access during the test.
4. **Check the first day.** Compare the first paid form submission with the correct Page, form and campaign IDs. If it is missing, check lead permissions, filters and timezone before spending more. Keep a secure manual record and pause the new pilot if you cannot retrieve leads.

## What to measure

Each day, compare Ads Manager's **Amount spent** by campaign and day with deduplicated form submissions in the same timezone. If the ad account doesn't report in IST, reconcile the time boundaries before comparing. A missing report isn't ₹0. Don't book the report and the card debit as two expenses.

After a week, compare **spend ÷ qualified leads** and **spend ÷ distinct enrolled students** from those leads. Mark a lead qualified only after confirming genuine course interest and fit. Count each student once across the period and allow time for later enrolments. Use N/A for missing spend or zero outcomes. Verified fees are collections, not profit. Don't raise the budget just because clicks or cheap leads increased.
