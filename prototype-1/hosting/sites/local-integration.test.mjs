// Local edge-to-backend rehearsal. The configured external hostname is replaced
// with loopback by the test shim: not a TLS, Caddy, Sites or platform auth test.
import test from "node:test";
import assert from "node:assert/strict";
import {spawn} from "node:child_process";
import {once} from "node:events";
import {randomBytes} from "node:crypto";
import {mkdtemp, rm} from "node:fs/promises";
import {tmpdir} from "node:os";
import {join} from "node:path";
import {fileURLToPath} from "node:url";
import edge from "./worker/index.js";

test("private Worker → Python owner session → SQLite reads & write → logout", {timeout:20000}, async t => {
  const dir = await mkdtemp(join(tmpdir(), "ditr-edge-check-"));
  const env = {
    DITR_ORIGIN: "https://studio.example.test",
    DITR_BACKEND: "https://api.example.test",
    DITR_OWNER_ID: "fictional-owner",
    DITR_EDGE_TOKEN: randomBytes(32).toString("hex"),
    DITR_MCP_TOKEN: randomBytes(32).toString("hex"),
  };
  const password = randomBytes(24).toString("hex");
  const child = spawn("python3", ["-B", fileURLToPath(new URL("../../api/server.py", import.meta.url)),
    "--port", "0", "--db", join(dir, "owner.sqlite")], {
    env:{PATH:process.env.PATH, ...env, DITR_DEMO_PASSWORD:password}, stdio:["ignore","pipe","inherit"],
  });
  t.after(async () => {
    if (child.exitCode === null && child.pid && !child.signalCode) {
      const exited = once(child, "exit");
      child.kill();
      await exited;
    }
    await rm(dir, {recursive:true, force:true}); // only the temporary synthetic database
  });
  const [stdout] = await Promise.race([once(child.stdout, "data"), once(child,"exit")]);
  const local = String(stdout).match(/http:\/\/127\.0\.0\.1:\d+/)?.[0];
  assert.ok(local, "missing loopback backend");
  const localFetch = globalThis.fetch;
  const noBearer = await localFetch(local + "/login", {redirect:"manual"});
  assert.equal(noBearer.status, 403);
  t.mock.method(globalThis, "fetch", (address, options) => {
    assert.equal(new URL(address).origin, env.DITR_BACKEND);
    assert.equal(options.redirect, "manual");
    return localFetch(local + new URL(address).pathname, options);
  });
  let cookie = "", csrf = "";
  const send = async (path, data) => {
    const headers = {"oai-authenticated-user-id":env.DITR_OWNER_ID, cookie};
    const opts = {headers};
    if (data) {
      const form = data instanceof URLSearchParams;
      Object.assign(headers, {origin:env.DITR_ORIGIN, "x-csrf-token":csrf, "sec-fetch-site":"same-origin",
        "content-type":form ? "application/x-www-form-urlencoded" : "application/json"});
      Object.assign(opts, {method:"POST", body:form ? data.toString() : JSON.stringify(data)});
    }
    return edge.fetch(new Request(env.DITR_ORIGIN + path, opts), env);
  };
  assert.equal((await send("/api/session")).status, 401);
  assert.equal((await send("/")).headers.get("location"), "/login");
  const login = await send("/login", new URLSearchParams({password}));
  assert.equal(login.status, 303);
  const setCookie = login.headers.get("set-cookie");
  assert.match(setCookie, /HttpOnly; Secure; SameSite=Strict/);
  cookie = setCookie.split(";")[0];
  for (const path of ["/", "/assets/main.js", "/style.css", "/ui.js", "/leads", "/ledger",
    "/ads", "/drafts", "/tools", "/scan", "/backup", "/api/inbox",
    ...["overview","activity","leads","calendar","fees","ads","settings"].map(tab=>"/api/view/"+tab)]) {
    const response = await send(path);
    assert.equal(response.status, 200, path);
    await response.arrayBuffer();
  }
  const report = {action:"spend",campaign_id:"demo-1",day:"2025-01-01",amount:"200"};
  assert.equal((await send("/api/action/ads",report)).status,403);
  csrf = (await (await send("/api/session")).json()).csrf;
  assert.ok(csrf);
  assert.equal((await send("/api/action/ads",report)).status,200);
  const mcp = await send("/mcp", {id:1, jsonrpc:"2.0", method:"tools/list"});
  assert.equal(mcp.status,200);
  assert.ok((await mcp.json()).result.tools.length > 0);
  const logout = await send("/logout", new URLSearchParams({csrf}));
  assert.equal(logout.status,303);
  assert.match(logout.headers.get("set-cookie"), /Max-Age=0/);
  assert.equal((await send("/api/view/fees")).status,401);
  // Simulated trusted dispatch, no browser cookie or CSRF. The service
  // credential can call the narrow read endpoint, but not a mutation route.
  const rpc = (method,params={},config=env,path="/mcp") => edge.fetch(
    new Request(env.DITR_ORIGIN+path, {
      method:"POST", headers:{"oai-authenticated-user-id":env.DITR_OWNER_ID, "content-type":"application/json"},
      body:JSON.stringify({jsonrpc:"2.0", id:1, method, params}),
    }), config);
  assert.equal((await rpc("tools/list", {}, {...env,DITR_MCP_TOKEN:"x".repeat(64)})).status, 403);
  assert.equal((await rpc("tools/list", {}, env, "/api/action/fees")).status, 403);
  const discovery = await (await rpc("server/discover")).json();
  assert.ok(discovery.result.supportedVersions.includes("2026-07-28"));
  const tools = await (await rpc("tools/list")).json();
  assert.equal(tools.result.tools.length, 6);
  const outcome = await (await rpc("tools/call", {name:"enrollment_balance",arguments:{enrollment_id:1}})).json();
  assert.equal(outcome.result.isError, false);
  assert.equal(outcome.result.structuredContent.due_paise, 1_200_000);
});
