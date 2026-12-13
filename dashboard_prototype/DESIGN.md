# DESIGN.md — Spectra-style dashboards

**Use this file to recreate the DITR dashboard design, or apply the same visual system to a different business.** Keep the shell, card hierarchy, interaction patterns and motion. Replace the logo, copy, data, currency and module labels. This is a UI specification, not a workflow or authorization spec.

- **Visual reference:** [Spectra, Dashboard v64](https://codexrui.com/components/dashboard-v64), as seen in the supplied desktop recording.
- **Implemented example:** [Private DITR dashboard prototype](https://ditr-dashboard-prototype.luckyyew64.chatgpt.site).
- **Match target:** the prototype’s visual and interaction system. Do not claim pixel-perfect parity with the original. Browser zoom and browser chrome in the recording are not part of the UI. Mobile layouts and the circular theme transition are adaptations.

## 1. The visual idea

A quiet, neutral workspace with a floating pill nav and a narrow icon rail. Use the outer canvas, the shell, flat white cards, and tinted wells to create depth. Reserve saturated color for one featured KPI, chart data, and small status cues. The dashboard should feel useful before it feels decorative: one glance should answer what changed, what needs attention, and where to click.

**Keep:** a balanced three-part header, black/white active pills, asymmetrical overview, one accent card, and compact functional data views.
**Avoid:** full-width colorful banners, glass over every surface, gradients on all cards, giant empty hero sections, and a separate design language for every route.

## 2. Tokens and geometry

Use semantic tokens so the same theme styles every route. These are implemented values, not guesses at the original CSS.

| Token | Light | Dark |
|---|---:|---:|
| Outer canvas | `#e4e4e4` | `#101012` |
| Workspace surface | `#f0f0f0` | `#141416` |
| Card panel | `#fcfcfc` | `#1b1b1e` |
| Inner well | `#f1f1f1` | `#242427` |
| Primary ink | `#151515` | `#f1f1f2` |
| Muted text | `#5e5e5e` | `#aaaab1` |
| Divider | `#e3e3e3` | `#313136` |

| Palette | Primary | Color 2 | Color 3 | Color 4 |
|---|---|---|---|---|
| Lagoon (default) | `#169e82` | `#ef6554` | `#e9b842` | `#9056ed` |
| Spectrum | `#6639ea` | `#eb3b83` | `#a5ef45` | `#f2a12d` |
| Citrus | `#e84c2d` | `#e9ab22` | `#29b56c` | `#7541e8` |
| Berry | `#bf236b` | `#793be8` | `#ed895c` | `#3ac58b` |

- **Desktop workspace:** max 1280 px; width `min(1280px, calc(100% - 48px))`; 24 px top margin; 16/32/24 px top/side/bottom padding; 27 px top corners.
- **Geometry:** 17 px grid gaps; 18 px panel radius; 12–14 px well radius; fully rounded pills. Main rail is 39 px plus an 18 px gap. Typical panel padding is 13–16 px; use light contrast rather than heavy shadows to separate nested surfaces.
- **Type:** `Inter, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif`; the prototype does not bundle a font. Main heading `clamp(28px, 2.45vw, 37px)`, weight 600, mildly tight tracking. Use 14 px supporting copy, 12–13 px compact table/meta labels, and tabular numerals for reporting. Display totals ~24–30 px. Keep compact data legible at zoom.
- **Icons and status:** Simple outline icons with consistent sizing. A colored dot is secondary to a written status. Use same-sized avatars/marks and prefer initials or original assets over borrowed imagery.

## 3. Shell and page components

### Header and navigation

At desktop widths, brand pill at left, segmented route pill centered, icon utilities and account pill right. The left rail repeats quick navigation and keeps theme and palette controls above routes. Use one shared set of route IDs and active states (`aria-current="page"`). After navigation, focus the main region, set the document title, and keep deep links and browser back/forward working. Global search opens an accessible modal, filters route names, supports Enter and Escape, and uses Ctrl/⌘+K.

### Overview

1. **First row:** three equal-width panels. Left: a leading total, change label, two actions and three nested breakdown tiles. Middle: 2×2 KPIs with only the first tile using a tinted gradient. Right: a compact eight-period stacked chart in a gray well with axis labels, legend and focusable data points.
2. **Second row:** one narrow left column with a segmented budget/progress bar and a horizontal campaign-card strip; a recent-activity table spans the other two columns. The table has search, status filtering, selectable rows and detail access.
3. Never let number widths, card carousels or table column minima expand the page. Use `minmax(0, 1fr)` for grid tracks, `min-inline-size: 0` for scrollable children, and internally scrollable tables and carousels. Keep visible focus on controls inside them.

| Screen | Pattern to recreate | Working interaction |
|---|---|---|
| Activity | Four summary tiles, transactions beside a narrow recent feed | Search, status filter, sort, row details, export only when actually implemented |
| Leads / Pipeline | Summary tiles and five stage columns, tinted leading edges, compact cards | Search/filter by source; detail dialog and stage edit as keyboard/touch alternative to drag |
| Schedule | Month grid and selected-day inspector; upcoming list below | Previous/next/Today, day selection, and date-specific entries |
| Fees / Records | Status totals and a two-pane list/detail view | Status filters, record selection, clearly labeled sample receipt or draft |
| Ads / Reports | Three metric panels over a campaign table | Show spend, leads, and enrollments as distinct measures; distinguish unknown from zero |
| Settings | Side tabs, two visual theme tiles, four palette cards, separate motion controls | Theme, palette, reduce motion, replay; only appearance persists in this prototype |

### Resizing

At **820 px viewport width** or below, move horizontal navigation onto its own row, turn the rail into compact utilities, and stack the page. The overview uses **container width**, not just device width: 3 columns above 1020 px; 2 down to 710 px; 1 at 710 px and below. Keep nested charts, tables and pipelines independently readable or scrollable. Collapse split details beneath their list and keep the selected item obvious. Use larger targets on touch. Do not hide essential actions to make a screenshot fit.

## 4. Motion specification

| Effect | Implemented behavior |
|---|---|
| Page arrival | Heading rises 8 px and fades over 340 ms; view follows with a 50 ms offset and 380 ms duration |
| Overview stagger | Card entrance ~380 ms; secondary panel offsets step through 180–440 ms. Chart bars grow from the baseline rather than stretching text |
| KPI count-up | Leading total starts at 710 ms and settles over 1630 ms. First KPI starts at 845 ms; next three step by 85 ms, each over 1350 ms. Breakdown starts at 990 ms and steps by 70 ms, each over 1170 ms |
| Count curve | `1 - (1 - progress)^4`. Preserve a stable width, show the final number to assistive tech, stop the loop when the view unmounts, and never change the underlying data |
| Search/details overlay | Dim and lightly blur behind the dialog; content enters with a small rise/scale in about 200 ms. Focus stays in the dialog, close returns focus, Escape works |
| Theme/palette | Approximate the reference’s organic reveal with a **350 ms** circle originating at the pointer. Keyboard actions use a stable fallback origin. No transition if unsupported; the appearance still changes. The overlay must not block subsequent clicks |
| Reduce motion | Honor both the OS preference and in-app setting. Skip transitions and counts, show final values immediately, and keep every action available |

The clip is 3410×1938 at 60 fps (6,265 decoded frames). Use it for settling and timing, not as a screenshot asset. Useful windows: Overview intro around 9.75–12.25 s, Activity entry around 12.4–14.3 s, lead-board entry and modal around 40.65–49.40 s, and theme wipe around 86.72–87.03 s. The filmed wipe was about 317 ms in the inspected zoomed sequence; 350 ms is the chosen implementation, not an assertion about the original.

## 5. Rebuild and verify

1. **Set the brief.** Identify the main daily decision, roles, records and allowed actions. Ask only for missing business rules; use clearly fictional fixtures for a prototype. Keep visual presentation distinct from consent, permissions and backend state.
2. **Use the workflow kit.** In `my-workflow/web/clone_design`, map recording pre-state → action → post-state, extract native-FPS frames around transitions, sample flat colors from extracted PNGs, and record which observations are measured vs adapted. Keep raw recordings, browser artifacts and captured data outside shipped source.
3. **Build shared first.** Implement the semantic tokens, shell and controls, then the overview and route modules. In the reference implementation, `dist/index.html` is the shell; `dist/shell.css` and `dist/main.js` own layout, routing, search and appearance; dedicated JS/CSS pairs own each data view. Vanilla ES modules work without dependencies or a build step. No browser-only credential or private student record belongs in source.
4. **Check functionality with fixtures.** Try filtering a transaction, moving a sample lead (with keyboard as well as pointer), changing the calendar month, opening an overdue record, toggling dark/palette, and checking reduced motion. Verify an empty search, Escape/focus return, and back/forward. Ensure totals reconcile across screens and fake actions cannot look like real payments or sends.
5. **Compare at 375, 768 and 1440 px.** Check default/light and dark, page load before interaction, active transitions, and settled states. Record any intentional deviations from the video. Test every route for horizontal **document** overflow, not just the landing page. Scrolling inside a table or board is allowed. Verify the action result rather than assuming a click worked.

The DITR prototype passed the seven-screen browser width checks and representative search, sample-stage change, month navigation, overdue receipt and appearance interactions. A 375 px overflow in the overview’s campaign strip/table was fixed by keeping their scroll contained. The first tablet nav overflow was fixed by switching composition sooner. The original site, actual phones, live data and integrations were not part of these checks.
