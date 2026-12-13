# DITR Flow Tools · private ChatGPT pilot

Six read-only ChatGPT tools for a **fictional** DITR snapshot. This worker does not connect to the dashboard database, a model API, Meta, WhatsApp, or a bank. Fixed sample data is deliberate so the install can be tested before any business records or credentials are connected.

| Tool | Try asking |
|---|---|
| `enrollment_balance` | “Use DITR Flow Tools to check fictional enrollment #1. How much is due?” |
| `course_counts` | “How many fictional students are enrolled?” |
| `followups_due` | “How many sample follow-ups were due on 13 Dec 2026?” |
| `expense_summary` | “What expenses are recorded in the demo?” |
| `meta_day` | “What was the demo ad spend and lead count on 12 Dec 2026?” |
| `reply_brief` | “Give me an unsent reply brief about fees in English.” |

First smoke-test expected: enrollment #1 owes **₹12,000** in the snapshot. A live ChatGPT connection is verified only if ChatGPT calls the tool and returns that value as fictional. Asking for a reply brief does not send a message. Do not enter actual payment information or student messages in this pilot.

## Build and check

From this directory:

```sh
npm test
node build.mjs /path/to/private-sites-checkout/worker/index.js
```

The resulting single Worker module fits the official Sites Worker ESM starter. Keep the Site’s assigned project ID and add `"mcp"` to the `capabilities` array in its hosting manifest. Do not make the Site public. Package using the starter build + validation and deploy to the **owner-only** Site. Then connect the plugin Sites provisions; do not create another plugin by hand.

The server uses the authenticated Sites caller context and optionally a matching `DITR_OWNER_ID` pin. Do not serve this code on an arbitrary public host that trusts a client-supplied Sites header. For records beyond fictional data, use the [separate external-backend adapter](../../hosting/README.md) with independently authenticated owner access. See [OpenAI's Site plugin setup guide](https://help.openai.com/en/articles/20001547-hosting-a-plugin-with-chatgpt-sites).
