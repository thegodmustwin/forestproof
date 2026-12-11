const assert = require("node:assert/strict");
const fs = require("node:fs");
const Module = require("node:module");
const path = require("node:path");
const test = require("node:test");
const ts = require("typescript");

function loadTs(filename, dependencies = {}) {
  const absolute = path.join(__dirname, filename);
  const js = ts.transpileModule(fs.readFileSync(absolute, "utf8"), {
    compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2020 },
  }).outputText;
  const compiled = new Module(absolute, module);
  compiled.filename = absolute;
  compiled.paths = module.paths;
  const originalRequire = compiled.require.bind(compiled);
  compiled.require = (name) => name in dependencies ? dependencies[name] : originalRequire(name);
  compiled._compile(js, absolute);
  return compiled.exports;
}

class MockNextResponse extends Response {
  static json(value, options) { return Response.json(value, options); }
}

const config = loadTs("../src/lib/internal-api-config.ts");
const proxy = loadTs("../src/lib/owner-session-proxy.ts", {
  "next/server": { NextResponse: MockNextResponse },
  "@/lib/internal-api-config": config,
});
const loginRoute = loadTs("../src/app/api/owner/session/login/route.ts", {
  "@/lib/owner-session-proxy": proxy,
});
const sessionRoute = loadTs("../src/app/api/owner/session/route.ts", {
  "@/lib/owner-session-proxy": proxy,
});
const logoutRoute = loadTs("../src/app/api/owner/session/logout/route.ts", {
  "@/lib/owner-session-proxy": proxy,
});
const forestproofRoute = loadTs("../src/app/api/forestproof/[...path]/route.ts", {
  "next/server": { NextResponse: MockNextResponse },
  "@/lib/internal-api-config": config,
});

const TOKEN = "A".repeat(43); // synthetic test fixture only
const COOKIE_TOKEN = "C".repeat(43);
const CSRF = "S".repeat(48);
const SUBJECT = "owner";
const ORIGIN = "https://forestproof.example";
const COOKIE = `forestproof_owner_session=${COOKIE_TOKEN}; Max-Age=43200; Path=/; SameSite=strict; Secure; HttpOnly`;
const API_SESSION = { subject: SUBJECT, csrf_token: CSRF, expires_at: "2026-12-11T12:00:00Z" };
const ENV_KEYS = ["FORESTPROOF_API_MODE", "FORESTPROOF_OWNER_AUTH_ENABLED", "FORESTPROOF_INTERNAL_API_TOKEN",
  "FORESTPROOF_API_INTERNAL_BASE_URL", "WEB_ORIGIN"];

function prepare(t) {
  const old = Object.fromEntries(ENV_KEYS.map((key) => [key, process.env[key]]));
  const oldFetch = global.fetch;
  t.after(() => {
    for (const key of ENV_KEYS) {
      if (old[key] === undefined) delete process.env[key]; else process.env[key] = old[key];
    }
    global.fetch = oldFetch;
  });
  Object.assign(process.env, {
    FORESTPROOF_API_MODE: "live",
    FORESTPROOF_OWNER_AUTH_ENABLED: "true",
    FORESTPROOF_INTERNAL_API_TOKEN: TOKEN,
    FORESTPROOF_API_INTERNAL_BASE_URL: "http://127.0.0.1:8000/api/v1",
    WEB_ORIGIN: ORIGIN,
  });
}

function request(path, { method = "GET", headers = {}, body } = {}) {
  return new Request(`${ORIGIN}${path}`, { method, headers, body });
}

function loginRequest({ body = { username: SUBJECT, password: "synthetic-password-123" }, headers = {} } = {}) {
  return request("/api/owner/session/login", {
    method: "POST",
    headers: { Origin: ORIGIN, "Content-Type": "application/json", ...headers },
    body: JSON.stringify(body),
  });
}

test("owner login proxy forwards only the bounded credential payload and protects the cookie", async (t) => {
  prepare(t);
  let captured;
  global.fetch = async (url, options) => {
    captured = { url, options };
    return Response.json(API_SESSION, { headers: { "Set-Cookie": COOKIE } });
  };
  const response = await loginRoute.POST(loginRequest({ headers: {
    "X-Forestproof-Internal-Token": "browser-spoof",
    Cookie: "unrelated=client-cookie",
    "X-CSRF-Token": "client-spoof",
  } }));
  assert.equal(response.status, 200);
  assert.equal(captured.url, "http://127.0.0.1:8000/api/v1/owner/session/login");
  assert.equal(captured.options.method, "POST");
  assert.equal(captured.options.headers.get("X-Forestproof-Internal-Token"), TOKEN);
  assert.equal(captured.options.headers.get("Origin"), ORIGIN);
  assert.equal(captured.options.headers.get("Cookie"), null);
  assert.equal(captured.options.headers.get("X-CSRF-Token"), null);
  assert.deepEqual(JSON.parse(captured.options.body), { username: SUBJECT, password: "synthetic-password-123" });
  assert.equal(captured.options.cache, "no-store");
  assert.equal(captured.options.redirect, "error");
  assert.equal(response.headers.get("cache-control"), "no-store");
  assert.match(response.headers.get("set-cookie"), /HttpOnly/i);
  assert.match(response.headers.get("set-cookie"), /Secure/i);
  assert.match(response.headers.get("set-cookie"), /SameSite=strict/i);
  const text = await response.text();
  assert.ok(!text.includes(TOKEN) && !text.includes("synthetic-password-123") && !text.includes(COOKIE_TOKEN));
  assert.deepEqual(JSON.parse(text), API_SESSION);
});

test("login proxy rejects wrong origin, invalid JSON, extra fields and oversized bodies before upstream calls", async (t) => {
  prepare(t);
  let calls = 0;
  global.fetch = async () => { calls += 1; return Response.json(API_SESSION, { headers: { "Set-Cookie": COOKIE } }); };
  const wrongOrigin = await loginRoute.POST(loginRequest({ headers: { Origin: "https://attacker.example" } }));
  assert.equal(wrongOrigin.status, 403);
  const extra = await loginRoute.POST(loginRequest({ body: { username: SUBJECT, password: "synthetic-password-123", token: "must-not-pass" } }));
  assert.equal(extra.status, 400);
  const short = await loginRoute.POST(loginRequest({ body: { username: SUBJECT, password: "short" } }));
  assert.equal(short.status, 400);
  const wrongType = await loginRoute.POST(request("/api/owner/session/login", {
    method: "POST", headers: { Origin: ORIGIN, "Content-Type": "text/plain" }, body: "not json",
  }));
  assert.equal(wrongType.status, 400);
  const tooLarge = await loginRoute.POST(request("/api/owner/session/login", {
    method: "POST", headers: { Origin: ORIGIN, "Content-Type": "application/json", "Content-Length": "9000" }, body: "{}",
  }));
  assert.equal(tooLarge.status, 413);
  assert.equal(calls, 0);
});

test("login proxy fails closed when live owner auth is not configured", async (t) => {
  prepare(t);
  process.env.FORESTPROOF_OWNER_AUTH_ENABLED = "false";
  let called = false;
  global.fetch = async () => { called = true; return Response.json(API_SESSION, { headers: { "Set-Cookie": COOKIE } }); };
  const response = await loginRoute.POST(loginRequest());
  assert.equal(response.status, 503);
  assert.equal(called, false);
  assert.ok(!(await response.text()).includes(TOKEN));
});

test("LIVE case/data catch-all remains unavailable even when owner sessions are configured", async (t) => {
  prepare(t);
  let called = false;
  global.fetch = async () => { called = true; return Response.json({ items: [] }); };
  const response = await forestproofRoute.GET(request("/api/forestproof/cases"), {
    params: Promise.resolve({ path: ["cases"] }),
  });
  assert.equal(response.status, 503);
  assert.equal(called, false);
  assert.match((await response.json()).detail, /LIVE data proxy is not implemented/);
});

test("session proxy forwards only the owner cookie and returns the minimal no-store session", async (t) => {
  prepare(t);
  let captured;
  global.fetch = async (url, options) => { captured = { url, options }; return Response.json({ ...API_SESSION, ignored: "upstream-extra" }); };
  const response = await sessionRoute.GET(request("/api/owner/session", {
    headers: { Cookie: `unrelated=do-not-forward; forestproof_owner_session=${COOKIE_TOKEN}`, "X-Forestproof-Internal-Token": "spoof" },
  }));
  assert.equal(response.status, 200);
  assert.equal(captured.url, "http://127.0.0.1:8000/api/v1/owner/session");
  assert.equal(captured.options.method, "GET");
  assert.equal(captured.options.headers.get("Cookie"), `forestproof_owner_session=${COOKIE_TOKEN}`);
  assert.equal(captured.options.headers.get("X-Forestproof-Internal-Token"), TOKEN);
  assert.equal(captured.options.headers.get("X-Forestproof-Owner-Subject"), null);
  assert.equal(response.headers.get("cache-control"), "no-store");
  assert.equal(response.headers.get("vary"), "Cookie");
  assert.deepEqual(await response.json(), API_SESSION);
});

test("session proxy clears a missing or expired session without contacting the API", async (t) => {
  prepare(t);
  let calls = 0;
  global.fetch = async () => { calls += 1; return Response.json(API_SESSION); };
  const missing = await sessionRoute.GET(request("/api/owner/session", { headers: { Cookie: "unrelated=value" } }));
  assert.equal(missing.status, 401);
  assert.match(missing.headers.get("set-cookie"), /Max-Age=0/);
  const duplicate = await sessionRoute.GET(request("/api/owner/session", {
    headers: { Cookie: `forestproof_owner_session=${COOKIE_TOKEN}; forestproof_owner_session=${COOKIE_TOKEN}` },
  }));
  assert.equal(duplicate.status, 401);
  assert.equal(calls, 0);
});

test("logout proxy requires exact origin and CSRF, forwards only trusted headers, and expires the session", async (t) => {
  prepare(t);
  let captured;
  global.fetch = async (url, options) => { captured = { url, options }; return Response.json({ status: "signed_out" }); };
  const badOrigin = await logoutRoute.POST(request("/api/owner/session/logout", {
    method: "POST", headers: { Origin: "https://attacker.example", Cookie: `forestproof_owner_session=${COOKIE_TOKEN}`, "X-CSRF-Token": CSRF },
  }));
  assert.equal(badOrigin.status, 403);
  const badCsrf = await logoutRoute.POST(request("/api/owner/session/logout", {
    method: "POST", headers: { Origin: ORIGIN, Cookie: `forestproof_owner_session=${COOKIE_TOKEN}`, "X-CSRF-Token": "bad" },
  }));
  assert.equal(badCsrf.status, 401);
  assert.equal(captured, undefined);
  const response = await logoutRoute.POST(request("/api/owner/session/logout", {
    method: "POST", headers: { Origin: ORIGIN, Cookie: `unrelated=no; forestproof_owner_session=${COOKIE_TOKEN}`,
      "X-CSRF-Token": CSRF, "X-Forestproof-Internal-Token": "browser-spoof" },
  }));
  assert.equal(response.status, 200);
  assert.equal(captured.url, "http://127.0.0.1:8000/api/v1/owner/session/logout");
  assert.equal(captured.options.headers.get("Cookie"), `forestproof_owner_session=${COOKIE_TOKEN}`);
  assert.equal(captured.options.headers.get("X-CSRF-Token"), CSRF);
  assert.equal(captured.options.headers.get("X-Forestproof-Internal-Token"), TOKEN);
  assert.equal(captured.options.headers.get("Origin"), ORIGIN);
  assert.match(response.headers.get("set-cookie"), /Max-Age=0/);
  assert.equal(await response.text(), JSON.stringify({ status: "signed_out" }));
});

test("upstream failures are sanitized and never expose service credentials", async (t) => {
  prepare(t);
  global.fetch = async () => new Response(JSON.stringify({ detail: `private-upstream ${TOKEN}` }), { status: 401 });
  const failed = await loginRoute.POST(loginRequest());
  assert.equal(failed.status, 401);
  assert.ok(!(await failed.text()).includes(TOKEN));
  global.fetch = async () => { throw new Error(`connection included ${TOKEN}`); };
  const unavailable = await loginRoute.POST(loginRequest());
  assert.equal(unavailable.status, 502);
  assert.ok(!(await unavailable.text()).includes(TOKEN));
});
