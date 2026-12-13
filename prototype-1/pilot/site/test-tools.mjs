// Offline contract tests. These headers simulate Sites, not an independent auth layer.
// Run: node --test test-tools.mjs (or set DITR_TEST_BUNDLE to a local built worker).
import assert from "node:assert/strict";
import {after, mock, test} from "node:test";
import {pathToFileURL} from "node:url";

const network = mock.method(globalThis, "fetch", () => assert.fail("Unexpected outbound request"));
after(() => assert.equal(network.mock.callCount(), 0, "The sample must never call a provider"));
const {default: site} = await import(process.env.DITR_TEST_BUNDLE
  ? pathToFileURL(process.env.DITR_TEST_BUNDLE) : "./worker/index.js");

const day = "2026-12-13";
const previous = "2026-12-12";
const owner = "test-owner-only";
const identity = "oai-authenticated-user-id";
const version = "io.modelcontextprotocol/protocolVersion";
const rpc = (method, params = {}, id = 7) => ({jsonrpc: "2.0", method, params, id});
const tool = (name, args = {}) => rpc("tools/call", {name, arguments: args});
const sensitive = /test-owner-only|not-for-output|Learner 0\d|[\w.+-]+@[\w.-]+|\b(?:91[- ]?)?\d{10}\b|wa\.me\/|"(?:phone|email|lead_id|external_id|student_name|recipient|account|reference|inbox|token)"\s*:/i;

async function request(body, {method = "POST", path = "/mcp", user = owner, env = {}, headers} = {}) {
  const stream = body instanceof ReadableStream;
  const req = new Request("https://ditr.invalid" + path, {
    method, body: stream || typeof body === "string" ? body : JSON.stringify(body),
    ...(stream ? {duplex: "half"} : {}),
    headers: {"content-type": "application/json; charset=utf-8",
      ...(user === null ? {} : {[identity]: user}),
      "oai-authenticated-user-email": "not-for-output@example.invalid", ...headers},
  });
  const res = await site.fetch(req, env);
  assert.equal(res.headers.get("cache-control"), "private, no-store");
  assert.equal(res.headers.get("set-cookie"), null);
  const text = await res.text();
  assert.doesNotMatch(text, sensitive);
  return {status: res.status, headers: res.headers, text};
}

async function json(body, opts) {
  const res = await request(body, opts);
  assert.equal(res.status, 200);
  assert.match(res.headers.get("content-type"), /^application\/json\b/);
  const data = JSON.parse(res.text);
  assert.equal(data.jsonrpc, "2.0");
  assert.notEqual("error" in data, "result" in data);
  if (data.result) assert.equal(data.id, body.id);
  return data;
}

async function read(name, args) {
  const {result} = await json(tool(name, args));
  assert.equal(result.isError, false);
  assert.equal(result.content.length, 1);
  assert.equal(result.content[0].type, "text");
  assert.match(result.content[0].text, /fictional|synthetic/i);
  assert.equal(result.structuredContent.synthetic, true);
  assert.equal(result.structuredContent.snapshot_date, day);
  return result.structuredContent;
}

test("GET serves only the sample landing; MCP has one path and method", async () => {
  const home = await request(undefined, {path: "/", method: "GET"});
  assert.equal(home.status, 200);
  assert.match(home.headers.get("content-type"), /^text\/html/);
  assert.match(home.text, /fictional|synthetic|sample/i);
  assert.doesNotMatch(home.text, /<(script|form|iframe)\b/i);
  for (const path of ["/", "/mcp/", "/api/inbox", "/send", "/backup"]) {
    assert.equal((await request(rpc("tools/list"), {path})).status, 404);
  }
  for (const method of ["GET", "PUT", "DELETE", "OPTIONS"]) {
    const res = await request(undefined, {method});
    assert.equal(res.status, 405);
    assert.equal(res.headers.get("allow"), "POST");
  }
});

test("all RPCs require Sites identity; an optional owner pin rejects other viewers", async () => {
  const env = {DITR_OWNER_ID: owner};
  for (const message of [rpc("server/discover"), rpc("tools/list"), tool("course_counts")]) {
    for (const user of [null, "", "  ", "multiple, users", "x".repeat(257)]) {
      const denied = await request(message, {user, headers: {authorization: "Bearer not-for-output"}});
      assert.equal(denied.status, 403);
      assert.doesNotMatch(denied.text, /structuredContent|inputSchema/);
    }
    assert.equal((await request(message, {env, user: "other-user"})).status, 403);
    assert.ok((await json(message, {env})).result);
  }
});

test("discovery and notifications are stateless; legacy clients can initialize", async () => {
  const _meta = {[version]: "2026-07-28", "io.modelcontextprotocol/clientCapabilities": {},
    "io.modelcontextprotocol/clientInfo": {name: "test", version: "1"}};
  const {result} = await json(rpc("server/discover", {_meta}, "discovery"));
  assert.deepEqual(result.supportedVersions, ["2026-07-28"]);
  assert.deepEqual(result.capabilities, {tools: {}});
  assert.equal(result.resultType, "complete");
  assert.equal(result.cacheScope, "private");
  assert.equal(result.ttlMs, 0);
  const init = await json(rpc("initialize", {protocolVersion: "2025-11-25", capabilities: {},
    clientInfo: {name: "offline", version: "1"}}));
  assert.equal(init.result.protocolVersion, "2025-11-25");
  const notice = await request({jsonrpc: "2.0", method: "notifications/initialized"});
  assert.equal(notice.status, 202);
  assert.equal(notice.text, "");
  assert.ok((await json(rpc("ping", {}, 0))).result);
});

test("only six closed read schemas are advertised; no message, payment or ad actions run", async () => {
  const expected = {course_counts: ["course"], enrollment_balance: ["enrollment_id"],
    expense_summary: [], followups_due: ["as_of"], meta_day: ["day"], reply_brief: ["language", "topic"]};
  const {tools, cacheScope, ttlMs} = (await json(rpc("tools/list"))).result;
  assert.equal(cacheScope, "private");
  assert.equal(ttlMs, 0);
  assert.deepEqual(tools.map(t => t.name).sort(), Object.keys(expected).sort());
  for (const {name, annotations, inputSchema} of tools) {
    assert.equal(annotations.readOnlyHint, true);
    assert.equal(annotations.openWorldHint, false);
    assert.equal(annotations.destructiveHint, false);
    assert.equal(inputSchema.type, "object");
    assert.equal(inputSchema.additionalProperties, false);
    assert.deepEqual(Object.keys(inputSchema.properties).sort(), expected[name]);
    const required = {enrollment_balance: ["enrollment_id"], reply_brief: ["topic"]};
    assert.deepEqual(inputSchema.required ?? [], required[name] ?? []);
  }
  for (const name of ["send_whatsapp", "draft_save", "post_payment", "verify_receipt",
    "launch_ad", "export_snapshot", "sql", "inbox", "constructor", "not-for-output"]) {
    assert.equal((await json(tool(name))).error.code, -32602, name);
  }
});

test("fixed seed: distinct enrollment counts, tuition due, expenses and permitted follow-ups", async () => {
  const balance = await read("enrollment_balance", {enrollment_id: 1});
  assert.equal(balance.currency, "INR");
  assert.deepEqual([balance.fee_paise, balance.paid_paise, balance.due_paise, balance.credit_paise],
    [1_200_000, 0, 1_200_000, 0]);
  for (const [args, n] of [[{}, 1], [{course: "Course A"}, 1], [{course: "Course B"}, 0]]) {
    const counts = await read("course_counts", args);
    assert.deepEqual([counts.student_count, counts.enrollment_count, counts.course_count], [n, n, n]);
  }
  const expenses = await read("expense_summary");
  assert.deepEqual([expenses.expense_count, expenses.total_paise], [0, 0]);
  const due = await read("followups_due");
  assert.deepEqual([due.as_of, due.due_count, due.overdue_count], [day, 1, 0]);
  assert.equal((await read("followups_due", {as_of: previous})).due_count, 0);
});

test("Meta spend is reported money, never the ad budget or zero for a missing report", async () => {
  const ads = await read("meta_day", {day: previous});
  assert.equal(ads.currency, "INR");
  assert.deepEqual([ads.day, ads.report_count, ads.reported_spend_paise, ads.lead_count,
    ads.verified_fee_paise], [previous, 1, 18_450, 2, 0]);
  const missing = await read("meta_day");
  assert.deepEqual([missing.day, missing.report_count, missing.reported_spend_paise], [day, 0, null]);
});

test("reply briefs stay generic, bilingual, and review-only", async () => {
  for (const topic of ["fees", "instalments", "schedule", "admission", "callback", "followup"]) {
    const en = await read("reply_brief", {topic});
    const hi = await read("reply_brief", {topic, language: "hinglish"});
    assert.deepEqual([en.language, hi.language], ["en", "hinglish"]);
    assert.notEqual(en.template, hi.template);
    for (const brief of [en, hi]) {
      assert.equal(brief.review_required, true);
      assert.equal(brief.topic, topic);
      assert.ok(brief.template && brief.facts);
      if (topic === "fees") assert.match(brief.template, /₹12,000/);
    }
  }
});

test("invalid and out-of-snapshot arguments cannot return data or echo private input", async () => {
  for (const [name, invalid] of Object.entries({
    enrollment_balance: [{}, ...[true, "1", 0, 1.5, 2, 2 ** 53].map(enrollment_id => ({enrollment_id}))],
    course_counts: [{course: "not-for-output"}, {course: "a".repeat(101)}],
    expense_summary: [{account: "not-for-output"}],
    followups_due: [{as_of: "2026-12-14"}, {as_of: "2026-2-01"}],
    meta_day: [{day: "2026-02-29"}, {day: "2026-12-14"}, {day: []}],
    reply_brief: [{}, {topic: ["fees"]}, {topic: "fees", language: "other"},
      {topic: "fees", message: "not-for-output"}, {topic: "fees", lead_id: 1}],
  })) {
    for (const args of invalid) {
      const {result} = await json(tool(name, args));
      assert.equal(result.isError, true, name);
      assert.equal(result.content[0].type, "text");
      assert.ok(!("structuredContent" in result));
    }
  }
});

test("invalid JSON, IDs, params and unimplemented methods fail without losing later calls", async () => {
  for (const [body, code] of [
    ["{", -32700], [[], -32600], [{}, -32600], [rpc("ping", {}, true), -32600],
    [rpc("ping", {}, "a".repeat(129)), -32600], [rpc("ping", {}, 2 ** 53), -32600],
    [rpc("tools/list", {_meta: []}), -32602], [rpc("resources/list"), -32601],
    [rpc("tools/call", []), -32602], [tool("course_counts", null), -32602],
    [rpc("tools/list", {_meta: {[version]: "2999-01-01"}}), -32022],
  ]) {
    assert.equal((await json(body)).error.code, code);
  }
  assert.ok((await json(rpc("ping"))).result);
});

test("JSON only; byte limit accounts for UTF-8, including absent or understated lengths", async () => {
  const ping = JSON.stringify(rpc("ping"));
  assert.equal((await request(ping, {headers: {"content-type": "text/plain"}})).status, 415);
  const atLimit = ping.padEnd(65_536);
  assert.ok(JSON.parse((await request(atLimit)).text).result);
  assert.equal((await request(atLimit + " ")).status, 413);
  const multibyte = JSON.stringify(tool("course_counts", {course: "₹".repeat(22_000)}));
  assert.equal((await request(multibyte, {headers: {"content-length": "1"}})).status, 413);
});

test("streamed JSON handles split UTF-8 and rejects truncation and cumulative overflow", async () => {
  const chunks = (...parts) => new ReadableStream({start(stream) {
    for (const part of parts) stream.enqueue(part);
    stream.close();
  }});
  const packet = new TextEncoder().encode(JSON.stringify(rpc("ping", {}, "₹")));
  const split = packet.indexOf(0xe2) + 1;
  const first = packet.slice(0, split);
  const accepted = await request(chunks(first, packet.slice(split)));
  assert.equal(JSON.parse(accepted.text).id, "₹");
  const truncated = await request(chunks(first));
  assert.equal(JSON.parse(truncated.text).error.code, -32700);
  const padding = new Uint8Array(65_537 - packet.length).fill(32);
  assert.equal((await request(chunks(packet, padding))).status, 413);
});
