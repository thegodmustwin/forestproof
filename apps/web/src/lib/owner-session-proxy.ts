import { type NextRequest, NextResponse } from "next/server";
import { internalApiConfig } from "@/lib/internal-api-config";

/** Must match services/api/app/owner_sessions.py. */
const sessionCookieName = "forestproof_owner_session";
const maxLoginBodyBytes = 8 * 1024;
const csrfTokenPattern = /^[A-Za-z0-9_-]{32,128}$/;
const subjectPattern = /^[a-z][a-z0-9_-]{0,62}$/;
const cookieTokenPattern = /^[A-Za-z0-9_-]{43,128}$/;

type OwnerSessionPayload = { subject: string; csrf_token: string; expires_at: string };

function response(body: Record<string, string>, status: number, extraHeaders: HeadersInit = {}): NextResponse {
  const headers = new Headers({
    "Cache-Control": "no-store",
    "Content-Type": "application/json; charset=utf-8",
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
    ...Object.fromEntries(new Headers(extraHeaders).entries()),
  });
  return NextResponse.json(body, { status, headers });
}

function unavailable(): NextResponse {
  return response({ detail: "Owner sign-in is not enabled for this deployment." }, 503);
}

function rejectedOrigin(): NextResponse {
  return response({ detail: "This sign-in request was not accepted. Reload the page and try again." }, 403);
}

function apiError(status: number, retryAfter?: string | null, clearCookie = false): NextResponse {
  const messages: Record<number, string> = {
    400: "The sign-in request is invalid. Check the fields and try again.",
    401: "The owner username or password is incorrect.",
    403: "This sign-in request was not accepted. Reload the page and try again.",
    429: "Too many sign-in attempts. Wait before trying again.",
    503: "Owner sign-in is temporarily unavailable.",
  };
  const headers = new Headers();
  if (clearCookie) headers.set("Set-Cookie", expiredSessionCookie());
  if (status === 429 && retryAfter && /^\d{1,4}$/.test(retryAfter)) {
    headers.set("Retry-After", String(Math.min(Number(retryAfter), 900)));
  }
  return response({ detail: messages[status] ?? "Owner sign-in is temporarily unavailable." }, status >= 400 && status < 500 ? status : 502, headers);
}

function expiredSessionCookie(): string {
  return `${sessionCookieName}=; Max-Age=0; Path=/; SameSite=Strict; Secure; HttpOnly`;
}

function ownerSessionConfig() {
  const config = internalApiConfig(process.env);
  return config?.ownerSession ? { base: config.base, ...config.ownerSession } : null;
}

function getSessionCookie(request: NextRequest): string | null {
  const raw = request.headers.get("cookie");
  if (!raw) return null;
  const values = raw.split(";").map((part) => part.trim())
    .filter((part) => part.startsWith(`${sessionCookieName}=`));
  if (values.length !== 1) return null;
  const value = values[0].slice(sessionCookieName.length + 1);
  return cookieTokenPattern.test(value) ? value : null;
}

async function readBoundedText(request: NextRequest): Promise<{ text?: string; tooLarge?: boolean }> {
  const declaredLength = request.headers.get("content-length");
  if (declaredLength && /^\d+$/.test(declaredLength) && Number(declaredLength) > maxLoginBodyBytes) {
    return { tooLarge: true };
  }
  if (!request.body) return { text: "" };
  const reader = request.body.getReader();
  const chunks: Uint8Array[] = [];
  let total = 0;
  try {
    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      total += value.byteLength;
      if (total > maxLoginBodyBytes) {
        try { await reader.cancel(); } catch { /* The request is already oversized; do not process it. */ }
        return { tooLarge: true };
      }
      chunks.push(value);
    }
  } finally {
    reader.releaseLock();
  }
  const bytes = new Uint8Array(total);
  let offset = 0;
  for (const chunk of chunks) {
    bytes.set(chunk, offset);
    offset += chunk.byteLength;
  }
  try {
    return { text: new TextDecoder("utf-8", { fatal: true }).decode(bytes) };
  } catch {
    return { text: "\u0000" };
  }
}

async function loginBody(request: NextRequest): Promise<{ body: string } | { tooLarge: true } | null> {
  const mediaType = request.headers.get("content-type")?.split(";", 1)[0].trim().toLowerCase();
  if (mediaType !== "application/json") return null;
  const input = await readBoundedText(request);
  if (input.tooLarge) return { tooLarge: true };
  try {
    const value: unknown = JSON.parse(input.text ?? "");
    if (!value || typeof value !== "object" || Array.isArray(value)) return null;
    const entries = Object.entries(value);
    if (entries.length !== 2 || !Object.prototype.hasOwnProperty.call(value, "username")
        || !Object.prototype.hasOwnProperty.call(value, "password")) return null;
    const { username, password } = value as { username?: unknown; password?: unknown };
    if (typeof username !== "string" || username.length < 1 || username.length > 63
        || typeof password !== "string" || password.length < 14 || password.length > 1024) return null;
    return { body: JSON.stringify({ username, password }) };
  } catch {
    return null;
  }
}

function validSessionPayload(value: unknown): value is OwnerSessionPayload {
  if (!value || typeof value !== "object" || Array.isArray(value)) return false;
  const payload = value as Record<string, unknown>;
  return typeof payload.subject === "string" && subjectPattern.test(payload.subject)
    && typeof payload.csrf_token === "string" && csrfTokenPattern.test(payload.csrf_token)
    && typeof payload.expires_at === "string" && payload.expires_at.length <= 80
    && Number.isFinite(Date.parse(payload.expires_at));
}

function validIssuedCookie(value: string | null): value is string {
  if (!value) return false;
  const parts = value.split(";").map((part) => part.trim());
  const match = new RegExp(`^${sessionCookieName}=([A-Za-z0-9_-]{43,128})$`).exec(parts[0] ?? "");
  const attributes = new Set(parts.slice(1).map((part) => part.toLowerCase()));
  return Boolean(match) && attributes.has("path=/") && attributes.has("secure")
    && attributes.has("httponly") && attributes.has("samesite=strict")
    && !parts.some((part) => /^domain=/i.test(part));
}

async function callApi(
  config: NonNullable<ReturnType<typeof ownerSessionConfig>>,
  path: "login" | "" | "logout",
  request: NextRequest,
  options: { body?: string; cookie?: string; csrf?: string } = {},
): Promise<Response> {
  const headers = new Headers({
    Accept: "application/json",
    Origin: config.origin,
    "X-Forestproof-Internal-Token": config.apiToken,
  });
  if (options.body !== undefined) headers.set("Content-Type", "application/json");
  if (options.cookie) headers.set("Cookie", `${sessionCookieName}=${options.cookie}`);
  if (options.csrf) headers.set("X-CSRF-Token", options.csrf);
  const endpoint = path === "login" ? "/owner/session/login" : path === "logout" ? "/owner/session/logout" : "/owner/session";
  return fetch(`${config.base}${endpoint}`, {
    method: request.method,
    headers,
    body: options.body,
    cache: "no-store",
    redirect: "error",
  });
}

async function readJson(response: Response): Promise<unknown> {
  try {
    return await response.json();
  } catch {
    return null;
  }
}

export async function ownerSessionLogin(request: NextRequest): Promise<NextResponse> {
  const config = ownerSessionConfig();
  if (!config) return unavailable();
  if (request.headers.get("origin") !== config.origin) return rejectedOrigin();
  const input = await loginBody(request);
  if (input && "tooLarge" in input) return response({ detail: "The sign-in request is too large." }, 413);
  if (!input) return response({ detail: "The sign-in request is invalid. Check the fields and try again." }, 400);
  try {
    const upstream = await callApi(config, "login", request, { body: input.body });
    if (!upstream.ok) return apiError(upstream.status, upstream.headers.get("retry-after"));
    const payload: unknown = await readJson(upstream);
    const cookie = upstream.headers.get("set-cookie");
    if (!validSessionPayload(payload) || !validIssuedCookie(cookie)) {
      return response({ detail: "Owner sign-in is temporarily unavailable." }, 502);
    }
    return response({ subject: payload.subject, csrf_token: payload.csrf_token, expires_at: payload.expires_at }, 200, { "Set-Cookie": cookie });
  } catch {
    return response({ detail: "Owner sign-in is temporarily unavailable." }, 502);
  }
}

export async function ownerSessionGet(request: NextRequest): Promise<NextResponse> {
  const config = ownerSessionConfig();
  if (!config) return unavailable();
  const origin = request.headers.get("origin");
  if (origin !== null && origin !== config.origin) return rejectedOrigin();
  const cookie = getSessionCookie(request);
  if (!cookie) return response({ detail: "No active owner session is available." }, 401, { "Set-Cookie": expiredSessionCookie() });
  try {
    const upstream = await callApi(config, "", request, { cookie });
    if (upstream.status === 401) return response({ detail: "The owner session has expired. Sign in again." }, 401, { "Set-Cookie": expiredSessionCookie() });
    if (!upstream.ok) return apiError(upstream.status);
    const payload: unknown = await readJson(upstream);
    if (!validSessionPayload(payload)) return response({ detail: "The owner session is unavailable. Sign in again." }, 502);
    return response({ subject: payload.subject, csrf_token: payload.csrf_token, expires_at: payload.expires_at }, 200, { Vary: "Cookie" });
  } catch {
    return response({ detail: "Owner sign-in is temporarily unavailable." }, 502);
  }
}

export async function ownerSessionLogout(request: NextRequest): Promise<NextResponse> {
  const config = ownerSessionConfig();
  if (!config) return unavailable();
  if (request.headers.get("origin") !== config.origin) return rejectedOrigin();
  const cookie = getSessionCookie(request);
  const csrf = request.headers.get("x-csrf-token");
  if (!cookie || !csrf || !csrfTokenPattern.test(csrf)) return response({ detail: "The owner session has expired. Sign in again." }, 401, { "Set-Cookie": expiredSessionCookie() });
  try {
    const upstream = await callApi(config, "logout", request, { cookie, csrf });
    if (!upstream.ok) return apiError(upstream.status, null, upstream.status === 401);
    return response({ status: "signed_out" }, 200, { "Set-Cookie": expiredSessionCookie() });
  } catch {
    return response({ detail: "Owner sign-in is temporarily unavailable." }, 502);
  }
}
