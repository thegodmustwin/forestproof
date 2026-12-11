"use client";

import { type FormEvent, useEffect, useState } from "react";

type Session = { subject: string; csrf_token: string; expires_at: string };
type Phase = "checking" | "signed_out" | "signed_in" | "unavailable" | "submitting";

function messageForStatus(status: number): string {
  if (status === 401) return "The username or password did not match. Check both and try again.";
  if (status === 403) return "This sign-in request was not accepted. Reload this page and try again.";
  if (status === 429) return "Too many sign-in attempts. Wait a little before trying again.";
  if (status === 503) return "Owner sign-in is not enabled or is temporarily unavailable.";
  return "Owner sign-in is temporarily unavailable. Try again in a moment.";
}

function expiryLabel(value: string): string {
  const time = new Date(value);
  return Number.isNaN(time.getTime()) ? "Session expiry unavailable" : `This session expires ${time.toLocaleString()}.`;
}

export function OwnerSignIn({ enabled }: { enabled: boolean }) {
  const [phase, setPhase] = useState<Phase>(enabled ? "checking" : "unavailable");
  const [session, setSession] = useState<Session | null>(null);
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);

  async function checkSession(): Promise<void> {
    setError(null);
    setPhase("checking");
    try {
      const response = await fetch("/api/owner/session", { method: "GET", cache: "no-store", credentials: "same-origin" });
      if (response.status === 401) {
        setSession(null);
        setPhase("signed_out");
        return;
      }
      if (!response.ok) throw new Error(messageForStatus(response.status));
      const result = await response.json() as Session;
      if (!result.subject || !result.csrf_token || !result.expires_at) throw new Error("The owner session response was incomplete.");
      setSession(result);
      setPhase("signed_in");
    } catch (cause) {
      setSession(null);
      setError(cause instanceof Error ? cause.message : "Owner sign-in is temporarily unavailable.");
      setPhase("unavailable");
    }
  }

  useEffect(() => {
    if (!enabled) return;
    let active = true;
    void fetch("/api/owner/session", { method: "GET", cache: "no-store", credentials: "same-origin" })
      .then(async (response) => {
        if (!active) return;
        if (response.status === 401) {
          setPhase("signed_out");
          return;
        }
        if (!response.ok) throw new Error(messageForStatus(response.status));
        const result = await response.json() as Session;
        if (!result.subject || !result.csrf_token || !result.expires_at) throw new Error("The owner session response was incomplete.");
        if (active) {
          setSession(result);
          setPhase("signed_in");
        }
      })
      .catch((cause: unknown) => {
        if (!active) return;
        setError(cause instanceof Error ? cause.message : "Owner sign-in is temporarily unavailable.");
        setPhase("unavailable");
      });
    return () => { active = false; };
  }, [enabled]);

  async function submit(event: FormEvent<HTMLFormElement>): Promise<void> {
    event.preventDefault();
    setError(null);
    setPhase("submitting");
    try {
      const response = await fetch("/api/owner/session/login", {
        method: "POST",
        credentials: "same-origin",
        cache: "no-store",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ username, password }),
      });
      if (!response.ok) throw new Error(messageForStatus(response.status));
      const result = await response.json() as Session;
      if (!result.subject || !result.csrf_token || !result.expires_at) throw new Error("The owner session response was incomplete.");
      setSession(result);
      setPassword("");
      setPhase("signed_in");
    } catch (cause) {
      setPassword("");
      setError(cause instanceof Error ? cause.message : "Owner sign-in is temporarily unavailable.");
      setPhase("signed_out");
    }
  }

  async function signOut(): Promise<void> {
    if (!session) return;
    setError(null);
    setPhase("submitting");
    try {
      const response = await fetch("/api/owner/session/logout", {
        method: "POST",
        credentials: "same-origin",
        cache: "no-store",
        headers: { "X-CSRF-Token": session.csrf_token },
      });
      if (response.status === 401 || response.ok) {
        setSession(null);
        setPhase("signed_out");
        return;
      }
      throw new Error(messageForStatus(response.status));
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Sign out could not be completed.");
      setPhase("signed_in");
    }
  }

  return (
    <div className="owner-session-panel">
      <div className="owner-session-panel__topline">
        <span className="owner-session-panel__signal" aria-hidden="true" />
        <span>OWNER ACCESS</span>
        <span className="owner-session-panel__mode">PRIVATE PILOT</span>
      </div>

      {!enabled && (
        <div className="owner-session-state" role="status">
          <h2>Owner sign-in is not enabled here.</h2>
          <p>This deployment has not been configured for private owner access. The public research experience remains available.</p>
          <a className="owner-text-link" href="/">Return to the public atlas <span aria-hidden="true">↗</span></a>
        </div>
      )}

      {enabled && phase === "checking" && (
        <div className="owner-session-state" role="status" aria-live="polite">
          <h2>Checking this browser…</h2>
          <p>ForestProof is looking for an existing owner session.</p>
        </div>
      )}

      {enabled && phase === "unavailable" && (
        <div className="owner-session-state" role="alert">
          <h2>We could not confirm owner access.</h2>
          <p>{error ?? "The private sign-in service is unavailable."}</p>
          <button className="owner-button owner-button--quiet" type="button" onClick={() => void checkSession()}>Try again</button>
        </div>
      )}

      {enabled && (phase === "signed_out" || phase === "submitting") && !session && (
        <>
          <div className="owner-session-panel__intro">
            <h2>Sign in to continue.</h2>
            <p>Use the owner account provisioned for this private pilot.</p>
          </div>
          <form className="owner-form" onSubmit={submit}>
            <label htmlFor="owner-username">Owner username</label>
            <input
              id="owner-username"
              name="username"
              type="text"
              autoComplete="username"
              autoCapitalize="none"
              spellCheck={false}
              required
              maxLength={63}
              value={username}
              onChange={(event) => setUsername(event.currentTarget.value)}
              disabled={phase === "submitting"}
            />
            <label htmlFor="owner-password">Password</label>
            <input
              id="owner-password"
              name="password"
              type="password"
              autoComplete="current-password"
              required
              minLength={14}
              maxLength={1024}
              value={password}
              onChange={(event) => setPassword(event.currentTarget.value)}
              disabled={phase === "submitting"}
            />
            {error && <p className="owner-form__error" role="alert">{error}</p>}
            <button className="owner-button" type="submit" disabled={phase === "submitting"}>
              {phase === "submitting" ? "Checking credentials…" : "Sign in securely"}
            </button>
            <p className="owner-form__privacy">Your password is sent to ForestProof over this site’s secure connection, then cleared after the sign-in request. The session cookie never contains your password.</p>
          </form>
        </>
      )}

      {enabled && (phase === "signed_in" || phase === "submitting") && session && (
        <div className="owner-session-state" role="status" aria-live="polite">
          <p className="owner-session-state__eyebrow">SESSION ESTABLISHED</p>
          <h2>You are signed in, {session.subject}.</h2>
          <p>{expiryLabel(session.expires_at)}</p>
          {phase === "submitting" && <p>Signing out securely…</p>}
          <div className="owner-session-state__limit">
            <strong>Live case access is still disabled.</strong>
            <span>This confirms the identity boundary only. Live storage, evidence recovery, and a verified source must be ready before owner review can begin.</span>
          </div>
          {error && <p className="owner-form__error" role="alert">{error}</p>}
          <button className="owner-button owner-button--quiet" type="button" onClick={() => void signOut()} disabled={phase === "submitting"}>
            {phase === "submitting" ? "Signing out…" : "Sign out"}
          </button>
        </div>
      )}
    </div>
  );
}
