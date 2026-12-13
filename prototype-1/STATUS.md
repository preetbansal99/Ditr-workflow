# Prototype 1 handoff

- The eight dashboard views read the same SQLite database. No frontend page falls back to the first design prototype's hard-coded demo data.
- In Chromium I signed in, opened all eight screens, saved a fictional lead-stage change, and reviewed and confirmed a simulated WhatsApp reply. The app showed that nothing was sent.
- Automated suites run: 38 Prototype 1, 34 original solo-demo, 5 SQLite portability, and 15 Node tests covering the ad funnel and Sites adapter. Rehearsed a SQLite database move and the private Worker relay in local tests; this does not verify a production deployment or a live plug-in install.
- **Not activated:** WhatsApp Business account/webhook or outbound messages, Meta ads or agency cutover, ChatGPT plugin or live model, actual student data, bank integrations, PostgreSQL/Supabase migration, or a hosted rollout. The existing design preview and `main` are unchanged.
- Start at [README.md](README.md), [plan_versionno.md](plan_versionno.md), and [DESIGN.md](DESIGN.md). Integration checklists: [WhatsApp](WHATSAPP.md), [ChatGPT](CHATGPT.md), [hosting](hosting/README.md).
