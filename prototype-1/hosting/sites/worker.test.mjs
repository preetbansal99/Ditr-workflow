// Unit fixtures intercept every upstream request. No platform access, credentials or external HTTP.
import test from "node:test";
import assert from "node:assert/strict";
import edge from "./worker/index.js";

const env = {
  DITR_ORIGIN: "https://studio.example.test",
  DITR_BACKEND: "https://api.example.test",
  DITR_OWNER_ID: "fictional-owner",
  DITR_EDGE_TOKEN: "a".repeat(48),
};
const identity = {"oai-authenticated-user-id": env.DITR_OWNER_ID};
const post = {method:"POST", body:"{}", headers:{origin:env.DITR_ORIGIN, "content-type":"application/json"}};
const session = "ditr_demo=" + "b".repeat(43);
function request(path = "/", init = {}, config = env) {
  return edge.fetch(new Request(env.DITR_ORIGIN + path, {
    ...init, headers:{...identity, ...init.headers},
  }), config);
}

function trap(t, response = () => new Response("OK")) {
  return t.mock.method(globalThis, "fetch", response).mock;
}

test("identity bootstrap exposes only the signed-in visitor's own ID; a service token is not a user", async t => {
  const fetch = trap(t);
  const bootstrap = await request("/whoami", {headers: {"oai-authenticated-user-email":"omit@example.test"}}, {});
  assert.deepEqual(await bootstrap.json(), {siteUserId: env.DITR_OWNER_ID});
  assert.equal((await request("/", {headers:{"oai-authenticated-user-id":"", "oai-sites-authorization":"Bearer fake"}})).status, 403);
  assert.equal((await request("/api/view/fees", {headers:{"oai-authenticated-user-id":"wrong-owner"}})).status, 403);
  assert.equal((await request("/", {}, {...env, DITR_OWNER_ID:undefined})).status, 403);
  assert.equal(fetch.callCount(), 0);
});

test("configuration, origin, route and method fail closed", async t => {
  const fetch = trap(t);
  for (const backend of ["", "http://api.example.test", env.DITR_ORIGIN, "https://api.test/path", "https://u:p@api.test", "https://127.0.0.1"]) {
    assert.equal((await request("/", {}, {...env, DITR_BACKEND:backend})).status, 503);
  }
  assert.equal((await request("/", {}, {...env, DITR_EDGE_TOKEN:"short"})).status, 503);
  assert.equal((await request("/", {}, {...env, DITR_ORIGIN:"https://wrong.example.test"})).status, 403);
  for (const path of ["/api/view/admin", "//foreign.example.test", "/assets/.env", "/api/action/fees", "/mcp", "/secret"]) {
    assert.equal((await request(path)).status, 404);
  }
  assert.equal((await request("/logout", {method:"DELETE"})).status, 404);
  for (const headers of [{}, {origin:"null"}, {origin:"https://evil.example.test"}, {...post.headers,"sec-fetch-site":"cross-site"}]) {
    assert.equal((await request("/login", {...post,headers})).status, 403);
  }
  assert.equal(fetch.callCount(), 0);
});

test("only the configured bearer, origin, DITR cookie, CSRF and expected headers are relayed", async t => {
  const fetch = trap(t);
  const payload = '{"draft":"₹2,000"}';
  const response = await request("/api/inbox?next=https://evil.example.test", {
    ...post, body:payload,
    headers:{...post.headers, cookie:"platform=private; " + session + "; other=n", "x-csrf-token":"example",
      "oai-authenticated-user-email":"private@example.test", "x-ditr-origin":"wrong",
      "x-forwarded-host":"wrong", "oai-sites-authorization":"fake", authorization:"fake"},
  });
  assert.equal(response.status, 200);
  const [url, options] = fetch.calls[0].arguments;
  assert.equal(url, env.DITR_BACKEND + "/api/inbox");
  assert.equal(options.redirect, "manual");
  assert.equal(new TextDecoder().decode(options.body), payload);
  assert.deepEqual(Object.fromEntries(options.headers), {
    ...post.headers, authorization:"Bearer " + env.DITR_EDGE_TOKEN,
    "x-ditr-origin":env.DITR_ORIGIN, cookie:session, "x-csrf-token":"example",
  });
});

test("oversized requests including untrusted Content-Length and empty uploads never reach the backend", async t => {
  const fetch = trap(t);
  for (const [path, size] of [["/scan", 2_020_001], ["/mcp", 256_001], ["/login", 0]]) {
    const result = await request(path, {...post, headers:{...post.headers, "content-length":"1"}, body:"x".repeat(size)});
    assert.equal(result.status, 413);
  }
  assert.equal(fetch.callCount(), 0);
});

test("return only host-only secure session cookies, safe 303 redirects and uncached responses", async t => {
  const queue = [
    {location:"/", "set-cookie":session + "; Domain=wrong.test", "x-debug":"omit"},
    {location:"/login", "set-cookie":"ditr_demo=; Max-Age=0"},
    {location:"https://other.test/"},
    {location:"/", "set-cookie":"foreign=bad"},
  ];
  const fetch = trap(t, () => new Response(null, {status:303, headers:queue.shift()}));
  const login = await request("/login", post);
  assert.equal(login.status, 303);
  assert.equal(login.headers.get("location"), "/");
  assert.equal(login.headers.get("set-cookie"), session + "; Path=/; HttpOnly; Secure; SameSite=Strict");
  assert.equal(login.headers.get("cache-control"), "private, no-store");
  assert.equal(login.headers.get("referrer-policy"), "same-origin");
  assert.equal(login.headers.get("x-debug"), null);
  const logout = await request("/logout", post);
  assert.match(logout.headers.get("set-cookie"), /Max-Age=0/);
  assert.equal((await request("/login", post)).status, 502);
  assert.equal((await request("/login", post)).status, 502);
  assert.equal(fetch.callCount(), 4);
});

test("no retries on ambiguous network failure, no exception text returned", async t => {
  const fetch = trap(t, () => {throw new Error(env.DITR_EDGE_TOKEN);});
  const result = await request("/api/action/fees", post);
  assert.equal(result.status, 502);
  assert.equal((await result.text()).includes(env.DITR_EDGE_TOKEN), false);
  assert.equal(fetch.callCount(), 1);
});

const rpc = {method:"POST", headers:{"content-type":"application/json"}, body:'{"id":1,"jsonrpc":"2.0","method":"tools/list"}'};
const mcpEnv = {...env, DITR_MCP_TOKEN:"c".repeat(48)};

test("opt-in owner plugin call forwards only edge, configured origin, separate tool credential and JSON", async t => {
  const fetch = trap(t);
  const reply = await request("/mcp", {...rpc,headers:{...rpc.headers,"x-ditr-mcp-token":"user-supplied",authorization:"not-trusted"}},mcpEnv);
  assert.equal(reply.status, 200);
  const [url, options] = fetch.calls[0].arguments;
  assert.equal(url, env.DITR_BACKEND + "/mcp");
  assert.deepEqual(Object.fromEntries(options.headers), {
    "content-type":"application/json", "x-ditr-mcp-token":mcpEnv.DITR_MCP_TOKEN,
    authorization:"Bearer " + env.DITR_EDGE_TOKEN, "x-ditr-origin":env.DITR_ORIGIN,
  });
  assert.equal(options.redirect, "manual");
  assert.equal(new TextDecoder().decode(options.body), rpc.body);
});

test("no implicit delegation for disabled/reused secrets, other owners, browser headers, forms or non-tool paths", async t => {
  const fetch = trap(t);
  for (const token of [undefined, "", "short", env.DITR_EDGE_TOKEN]) {
    assert.equal((await request("/mcp",rpc,{...env,DITR_MCP_TOKEN:token})).status,403);
  }
  for (const extra of [{"oai-authenticated-user-id":"not-owner"},{"oai-authenticated-user-id":""},
    {origin:"https://other.example.test"},{origin:"null"},{origin:""},{"sec-fetch-mode":"cors"},
    {"sec-fetch-site":"same-origin"},{cookie:session},{"x-csrf-token":"test"},{referer:env.DITR_ORIGIN}]) {
    assert.equal((await request("/mcp",{...rpc,headers:{...rpc.headers,...extra}},mcpEnv)).status,403);
  }
  assert.equal((await request("/mcp",{...rpc,headers:{"content-type":"text/plain"}},mcpEnv)).status,415);
  assert.equal((await request("/api/inbox",rpc,mcpEnv)).status,403);
  assert.equal(fetch.callCount(),0);
});

test("even for enabled Sites an origin-bearing tool call stays on normal session + CSRF path", async t => {
  const fetch = trap(t);
  await request("/mcp", {...post,headers:{...post.headers,cookie:session, "x-ditr-mcp-token":"fake", "x-csrf-token":"csrf"}}, mcpEnv);
  const headers = fetch.calls[0].arguments[1].headers;
  assert.equal(headers.get("cookie"),session);
  assert.equal(headers.get("x-csrf-token"),"csrf");
  assert.equal(headers.has("x-ditr-mcp-token"),false);
});
