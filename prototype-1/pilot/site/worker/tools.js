/**
 * Stateless Sites MCP pilot. index.js enforces trusted Sites identity.
 * The only data below are projections of a fresh, fictional demo seed.
 * This module deliberately has no access to env, cookies, local DB or inbox.
 */
const SNAPSHOT = "2026-12-13";
const REPORT_DAY = "2026-12-12";
const MAX_BYTES = 65536;
const MODERN = "2026-07-28";
const LEGACY = ["2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05"];
const SERVER = {name: "ditr-flow-synthetic", version: "1.0.0"};
const PRIVATE = {cacheScope: "private", ttlMs: 0};
const GUIDANCE = "Fictional DITR snapshot only (13 Dec 2026, India). Never present these " +
  "figures as live dashboard, bank or Meta data. Use only sample enrollment #1 and Course A or B. " +
  "Money is INR paise; absent spend is unknown. Review drafts; nothing is saved or sent.";

// Keep these closed choices in sync with solo_demo/drafts.py. Never pass
// lead text, negotiated fees or arbitrary model instructions into a template.
const FAQ = {
  fees: {
    facts: "The listed Course A fee is ₹12,000. This is not a personal balance.",
    en: "Hi! The listed fee for Course A is ₹12,000. Would you like to know about payment options?",
    hinglish: "Hi! Course A ki listed fee ₹12,000 hai. Kya aap payment options ke baare mein bhi jaanna chahenge?"
  },
  instalments: {
    facts: "The listed Course A fee is ₹12,000. Instalments and discounts are unconfirmed.",
    en: "Course A is listed at ₹12,000. I’ll need to check whether instalments or a discount are available.",
    hinglish: "Course A ki listed fee ₹12,000 hai. Instalments ya discount available hain ya nahi, ye abhi confirm karna hoga."
  },
  schedule: {
    facts: "Start dates and weekend availability for Course A are unconfirmed.",
    en: "I don’t have confirmed timings for Course A yet. Would weekdays or weekends suit you better?",
    hinglish: "Course A ki timings abhi confirm nahi hain. Aapko weekdays suit karenge ya weekends?"
  },
  admission: {
    facts: "Course A eligibility, deadlines and seat availability are unconfirmed.",
    en: "I’ll need to check the entry requirements and deadlines for Course A. Which intake are you considering?",
    hinglish: "Course A ki eligibility aur deadline check karni hogi. Aap kis intake ke liye soch rahe hain?"
  },
  callback: {
    facts: "Ask whether a callback about Course A is wanted. No call has been scheduled.",
    en: "Would you prefer to discuss Course A here or by phone? If a call works better, what time suits you?",
    hinglish: "Course A ke baare mein yahin baat karna pasand karenge ya call par? Call ke liye kaunsa time sahi rahega?"
  },
  followup: {
    facts: "Ask if the person still wants help with Course A. No deadline or offers are confirmed.",
    en: "Hi! Do you still have questions about Course A? If you’d rather not receive follow-ups, just let me know.",
    hinglish: "Hi! Course A ke baare mein koi sawaal baaki hai? Agar aapko aur follow-ups nahi chahiye, bas bata dijiye."
  }
};

const DAY = {
  type: "string", format: "date", default: SNAPSHOT,
  description: "YYYY-MM-DD (IST), through 2026-12-13. Defaults to that fixed snapshot date, not today."
};
function defineTool(name, description, properties, required, run) {
  return {
    spec: {
      name, description: "Fictional sample only. " + description,
      inputSchema: {type: "object", properties, required, additionalProperties: false},
      annotations: {readOnlyHint: true, destructiveHint: false, idempotentHint: true, openWorldHint: false}
    },
    run
  };
}

// Match the Python bridge's field names. Sources are fixture references to
// local dashboard views, not URLs to private records exposed by this Site.
const TOOLS = [
  defineTool("enrollment_balance", "Check sample enrollment #1's agreed, verified, due and excess fee, in INR paise.",
    {enrollment_id: {type: "integer", enum: [1]}}, ["enrollment_id"], () => [
      {enrollment_id: 1, fee_paise: 1200000, paid_paise: 0, due_paise: 1200000,
        credit_paise: 0, currency: "INR", source: "/ledger#enrollment-1"},
      "Enrollment #1: ₹12,000 agreed, ₹0 verified, ₹12,000 due and ₹0 credit."
    ]),
  defineTool("course_counts", "Count distinct students, enrollments and courses, optionally for one course.",
    {course: {type: "string", enum: ["Course A", "Course B"]}}, [], ({course}) => {
      const n = course === "Course B" ? 0 : 1;
      return [
        {student_count: n, enrollment_count: n, course_count: n, source: "/ledger"},
        (course || "All courses") + (n ? ": 1 student, 1 enrollment, 1 course." : ": no enrolled students.")
      ];
    }),
  defineTool("expense_summary", "Count and total recorded expenses in INR paise, excluding ad reports.", {}, [], () => [
    {expense_count: 0, total_paise: 0, currency: "INR", source: "/ledger"},
    "No recorded expenses (₹0). An ad report is not an expense payment."
  ]),
  defineTool("followups_due", "Count permitted open follow-ups due or overdue. No contact details.",
    {as_of: DAY}, [], ({as_of = SNAPSHOT}) => {
      const due = as_of === SNAPSHOT ? 1 : 0;
      return [
        {as_of, due_count: due, overdue_count: 0, source: "/leads"},
        "Follow-ups due by " + as_of + " (IST): " + due + ", including 0 overdue. Permitted contacts only."
      ];
    }),
  defineTool("meta_day", "Reported spend, campaign leads and verified fees. Try 2026-12-12. Missing spend is unknown.",
    {day: DAY}, [], ({day = SNAPSHOT}) => {
      const found = day === REPORT_DAY;
      return [
        {day, report_count: found ? 1 : 0, reported_spend_paise: found ? 18450 : null,
          lead_count: found ? 2 : 0, leads_without_report: 0, unattributed_lead_count: 0,
          verified_fee_paise: 0, currency: "INR", source: "/ads"},
        "Meta on " + day + " (IST): " + (found ? "₹184.50 reported for 2 campaign leads." :
          "no spend report (spend unknown), 0 campaign leads.") + " ₹0 verified fees from this cohort."
      ];
    }),
  defineTool("reply_brief", "Preview a Course A FAQ reply for owner review. No inbox access, contact, save or send.",
    {topic: {type: "string", enum: Object.keys(FAQ)},
      language: {type: "string", enum: ["en", "hinglish"], default: "en"}},
    ["topic"], ({topic, language = "en"}) => {
      const {facts} = FAQ[topic];
      const template = FAQ[topic][language];
      return [
        {topic, language, facts, template, review_required: true, source: "/drafts",
          faq: "Course A • Fictional admissions FAQ v1 • 13 Dec 2026"},
        "Draft for owner review only. Nothing sent.\n" + template
      ];
    })
];

const record = value => value !== null && typeof value === "object" && !Array.isArray(value);
const only = (value, keys) => Object.keys(value).every(key => keys.includes(key));
function validInput({properties, required}, args) {
  if (!required.every(key => Object.hasOwn(args, key))) return false;
  return Object.entries(args).every(([key, value]) => {
    if (!Object.hasOwn(properties, key)) return false;
    const rule = properties[key];
    if (rule.enum) return rule.enum.includes(value);
    if (rule.format !== "date" || typeof value !== "string" || !/^[0-9]{4}-[0-9]{2}-[0-9]{2}$/.test(value)
      || value < "0001-01-01" || value > SNAPSHOT) return false;
    const date = new Date(value + "T00:00:00.000Z");
    return Number.isFinite(date.getTime()) && date.toISOString().slice(0, 10) === value;
  });
}

function rpcError(id, code, message, data) {
  return {jsonrpc: "2.0", id, error: {code, message, ...(data && {data})}};
}
function dispatch(body) {
  if (!record(body) || body.jsonrpc !== "2.0" || !only(body, ["id", "jsonrpc", "method", "params"]) ||
      typeof body.method !== "string" || !body.method || body.method.length > 128) {
    return rpcError(null, -32600, "Expected one JSON-RPC 2.0 request.");
  }
  const {method, id, params = {}} = body;
  if (id === undefined && method.startsWith("notifications/")) return null;
  if (!Number.isSafeInteger(id) &&
      !(typeof id === "string" && id.length > 0 && id.length <= 128 && !/[\p{C}\p{Zl}\p{Zp}]/u.test(id))) {
    return rpcError(null, -32600, "Invalid request ID.");
  }
  const invalid = () => rpcError(id, -32602, "Invalid named parameters.");
  const result = data => ({jsonrpc: "2.0", id, result: {
    resultType: "complete", _meta: {"io.modelcontextprotocol/serverInfo": SERVER}, ...data
  }});
  if (!record(params) || (params._meta !== undefined && !record(params._meta))) return invalid();
  const version = params._meta?.["io.modelcontextprotocol/protocolVersion"];
  if (version !== undefined && version !== MODERN) {
    if (typeof version !== "string" || !/^\d{4}-\d{2}-\d{2}$/.test(version)) return invalid();
    return rpcError(id, -32022, "Unsupported protocol version.", {supported: [MODERN], requested: version});
  }
  if (method === "initialize") {
    if (typeof params.protocolVersion !== "string" || !record(params.capabilities) ||
        !record(params.clientInfo) || !only(params, ["protocolVersion", "capabilities", "clientInfo", "_meta"])) return invalid();
    return result({protocolVersion: LEGACY.includes(params.protocolVersion) ? params.protocolVersion : LEGACY[0],
      serverInfo: SERVER, capabilities: {tools: {}}, instructions: GUIDANCE});
  }
  if (["ping", "server/discover", "tools/list"].includes(method) && !only(params, ["_meta"])) return invalid();
  if (method === "ping") return result({});
  if (method === "server/discover") return result({
    supportedVersions: [MODERN], capabilities: {tools: {}}, instructions: GUIDANCE, ...PRIVATE
  });
  if (method === "tools/list") return result({tools: TOOLS.map(tool => tool.spec), ...PRIVATE});
  if (method !== "tools/call") return rpcError(id, -32601, "Method not found.");
  const {name, arguments: args = {}} = params;
  if (!only(params, ["name", "arguments", "_meta"]) || typeof name !== "string" || !record(args)) return invalid();
  const tool = TOOLS.find(item => item.spec.name === name);
  if (!tool) return rpcError(id, -32602, "Unknown read tool.");
  if (!validInput(tool.spec.inputSchema, args)) return result({
    isError: true, content: [{type: "text", text: "Use only the listed fictional sample inputs and dates through " + SNAPSHOT + "."}]
  });
  const [data, text] = tool.run(args);
  return result({
    isError: false, structuredContent: {synthetic: true, snapshot_date: SNAPSHOT, ...data},
    content: [{type: "text", text: "Fictional DITR sample (" + SNAPSHOT + "), not live data. " + text}]
  });
}

// Bound streamed and chunked requests too, not just declared Content-Length.
async function boundedBody(request) {
  if (Number(request.headers.get("content-length")) > MAX_BYTES) return null;
  if (!request.body) return "";
  const reader = request.body.getReader();
  const decoder = new TextDecoder("utf-8", {fatal: true});
  let bytes = 0, text = "";
  try {
    for (;;) {
      const {done, value} = await reader.read();
      if (done) return text + decoder.decode();
      bytes += value.byteLength;
      if (bytes > MAX_BYTES) {
        void reader.cancel().catch(() => {});
        return null;
      }
      text += decoder.decode(value, {stream: true});
    }
  } finally {
    reader.releaseLock();
  }
}

export async function handleMcp(request) {
  const headers = {"cache-control": "private, no-store", "x-content-type-options": "nosniff"};
  if (new URL(request.url).pathname !== "/mcp") return new Response(null, {status: 404, headers});
  if (request.method !== "POST") return new Response(null, {status: 405, headers: {...headers, allow: "POST"}});
  const type = (request.headers.get("content-type") || "").split(";")[0].trim().toLowerCase();
  if (type !== "application/json") return new Response(null, {status: 415, headers});
  let body;
  try {
    const raw = await boundedBody(request);
    if (raw === null) return new Response(null, {status: 413, headers});
    body = JSON.parse(raw);
  } catch {
    return Response.json(rpcError(null, -32700, "Invalid JSON."), {headers});
  }
  const reply = dispatch(body);
  return reply === null ? new Response(null, {status: 202, headers}) : Response.json(reply, {headers});
}
