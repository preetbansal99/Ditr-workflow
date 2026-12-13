// Private ChatGPT Sites adapter. Only the Python app owns data and sessions.
// No JS bundle, cookie jar or caller-provided URL can supply the edge secret.
const FORM = new Set(["/login", "/leads", "/ledger", "/ads", "/drafts", "/tools", "/scan"]);
const GET = new Set(["/", "/backup", "/favicon.ico", "/api/session", "/api/inbox"]);
const POST = new Set(["/logout", "/api/inbox", "/mcp",
  "/api/action/leads", "/api/action/fees", "/api/action/ads", "/api/action/drafts"]);
const ASSET = /^\/(?:assets\/)?[a-z][a-z0-9_-]*\.(?:js|css|svg|woff2|png|webp)$/;
const VIEW = /^\/api\/view\/(?:overview|activity|leads|calendar|fees|ads|settings)$/;
const validToken = value => typeof value === "string" && /^[A-Za-z0-9._~-]{32,256}$/.test(value);
const COMMON = {
  "cache-control": "private, no-store",
  "referrer-policy": "same-origin",
  "x-content-type-options": "nosniff",
};
const halt = (status, message) => new Response(message, {status, headers: COMMON});

function origin(value) {
  // Canonical, bare HTTPS DNS origin only. No endpoints, paths or credentials.
  if (typeof value !== "string" || !/^https:\/\/[a-z0-9.-]+\.[a-z]{2,}$/.test(value)) return false;
  try { return new URL(value).origin === value; } catch { return false; }
}

function routeAllowed(path, method) {
  if (method === "POST") return FORM.has(path) || POST.has(path);
  return method === "GET" && (FORM.has(path) || GET.has(path) || ASSET.test(path) || VIEW.test(path));
}

// Streaming bodies have no trustworthy Content-Length. Materialize only a
// bounded Uint8Array, so fetch also sets Content-Length for the Python handler.
async function boundedBody(request, limit) {
  if (!request.body || Number(request.headers.get("content-length")) > limit) return null;
  const reader = request.body.getReader();
  const bytes = new Uint8Array(limit);
  let size = 0;
  for (;;) {
    const {done, value} = await reader.read();
    if (done) break;
    if (size + value.length > limit) {
      await reader.cancel();
      return null;
    }
    bytes.set(value, size);
    size += value.length;
  }
  return size ? bytes.subarray(0, size) : null;
}

function browserResponse(upstream, path) {
  const headers = new Headers(COMMON);
  for (const key of ["content-type", "content-security-policy", "content-disposition", "retry-after"]) {
    if (upstream.headers.has(key)) headers.set(key, upstream.headers.get(key));
  }
  // Never allow an origin redirect to carry our backend token off-site.
  if (upstream.status >= 300 && upstream.status < 400) {
    const target = upstream.headers.get("location");
    if (upstream.status !== 303 || !(target === "/" || FORM.has(target))) {
      return halt(502, "Invalid service redirect.");
    }
    headers.set("location", target);
  }
  // This app issues exactly one host-only cookie on sign-in and logout.
  if (upstream.headers.has("set-cookie")) {
    const value = upstream.headers.get("set-cookie");
    const match = /^ditr_demo=([a-zA-Z0-9_-]{32,128}|);/.exec(value);
    if (!match || !["/login", "/logout"].includes(path)) return halt(502, "Invalid sign-in response.");
    headers.set("set-cookie", "ditr_demo=" + match[1] + "; Path=/; HttpOnly; Secure; SameSite=Strict" +
      (match[1] ? "" : "; Max-Age=0"));
  }
  return new Response(upstream.body, {status: upstream.status, headers});
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    const id = request.headers.get("oai-authenticated-user-id");
    // Sites dispatch supplies this header, not a user-controlled browser field.
    // Do not run this adapter as a stand-alone Worker behind an arbitrary CDN.
    if (!id || id !== id.trim()) return halt(403, "Sign in to this private Site.");
    if (url.pathname === "/whoami" && request.method === "GET") {
      // Bootstrap the stable per-Site owner ID. No email, cookies or records.
      return new Response(JSON.stringify({siteUserId: id}), {
        headers: {...COMMON, "content-type": "application/json"},
      });
    }
    if (!env.DITR_OWNER_ID || id !== env.DITR_OWNER_ID) return halt(403, "Owner access only.");
    const {DITR_ORIGIN: site, DITR_BACKEND: backend, DITR_EDGE_TOKEN: token} = env;
    if (!origin(site) || !origin(backend) || site === backend || !validToken(token)) {
      return halt(503, "Private backend is not configured.");
    }
    if (url.origin !== site || (request.headers.has("host") && request.headers.get("host") !== url.host)) {
      return halt(403, "Invalid Site origin.");
    }
    const path = url.pathname;
    if (!routeAllowed(path, request.method)) return halt(404, "Not found.");
    const headers = new Headers({"authorization": "Bearer " + token, "x-ditr-origin": site});
    // A private Sites plugin invocation is stateless. The platform identity
    // check above is mandatory; absence of browser headers is NOT identity.
    const delegated = path === "/mcp" && request.method === "POST" && !request.headers.has("origin");
    if (delegated) {
      if ([...request.headers.keys()].some(h =>
        h.startsWith("sec-fetch-") || ["cookie", "referer", "x-csrf-token"].includes(h))) {
        return halt(403, "Browser requests need the owner session.");
      }
      const mcp = env.DITR_MCP_TOKEN;
      if (!validToken(mcp) || mcp === token) return halt(403, "Remote tools disabled.");
      if (request.headers.get("content-type")?.split(";")[0].trim().toLowerCase() !== "application/json") {
        return halt(415, "JSON required.");
      }
      headers.set("x-ditr-mcp-token", mcp);
      headers.set("content-type", "application/json");
    }
    // Strip platform auth, unrelated cookies, forwarded-host and override headers.
    const sessions = (request.headers.get("cookie") || "").split(";").map(c => c.trim())
      .filter(c => /^ditr_demo=[a-zA-Z0-9_-]{32,128}$/.test(c));
    if (!delegated && sessions.length === 1) headers.set("cookie", sessions[0]);
    try {
      let body;
      if (request.method === "POST") {
        if (!delegated) {
          const fetchSite = request.headers.get("sec-fetch-site");
          if (request.headers.get("origin") !== site || (fetchSite && fetchSite !== "same-origin")) {
            return halt(403, "Wrong origin.");
          }
          for (const key of ["origin", "content-type", "x-csrf-token", "sec-fetch-site"]) {
            if (request.headers.has(key)) headers.set(key, request.headers.get(key));
          }
        }
        body = await boundedBody(request, path === "/scan" ? 2_020_000 : 256_000);
        if (!body) return halt(413, "Invalid upload size.");
      }
      // Query strings and fragments have no API meaning in Prototype 1.
      const controller = new AbortController();
      const timer = setTimeout(() => controller.abort(), 15_000);
      try {
        const upstream = await fetch(backend + path, {
          method: request.method, headers, redirect: "manual", body, signal: controller.signal,
        });
        return browserResponse(upstream, path);
      } finally {
        clearTimeout(timer);
      }
    } catch {
      return halt(502, "Could not reach DITR. Check the record before submitting again.");
    }
  },
};
