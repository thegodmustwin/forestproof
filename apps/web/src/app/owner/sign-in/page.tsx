import type { Metadata } from "next";
import Link from "next/link";
import { OwnerSignIn } from "@/components/owner-sign-in";
import { internalApiConfig } from "@/lib/internal-api-config";

export const dynamic = "force-dynamic";
export const metadata: Metadata = {
  title: "Owner sign-in | ForestProof",
  description: "Private owner access for the ForestProof research pilot.",
};

export default function OwnerSignInPage() {
  // Only pass a capability boolean into browser code, never server credentials.
  const enabled = Boolean(internalApiConfig(process.env)?.ownerSession);
  return (
    <div className="owner-access-page">
      <header className="owner-access-header">
        <Link className="owner-wordmark" href="/" aria-label="ForestProof public atlas">
          <span className="owner-wordmark__mark" aria-hidden="true"><svg viewBox="0 0 36 36" fill="none"><path d="M18 5 8 18h6L6 29h24l-8-11h6L18 5Z" stroke="currentColor" strokeWidth="1.7" strokeLinejoin="round" /><path d="M18 22v10" stroke="currentColor" strokeWidth="1.7" /></svg></span>
          <span>FORESTPROOF</span>
        </Link>
        <span className="owner-access-header__label">Private owner access</span>
      </header>

      <section className="owner-access-layout" aria-labelledby="owner-access-title">
        <div className="owner-access-story">
          <p className="owner-access-kicker">A private doorway to careful review</p>
          <h1 id="owner-access-title">Evidence earns a human response.</h1>
          <p className="owner-access-lede">The owner account is reserved for reviewing observations and recording what happens next. A satellite signal is a starting point for inquiry, never a verdict by itself.</p>

          <ol className="owner-access-flow" aria-label="How owner access works">
            <li><span>01</span><div><strong>Confirm the owner</strong><small>A private sign-in verifies who may review.</small></div></li>
            <li><span>02</span><div><strong>Keep the session private</strong><small>The browser receives an HttpOnly session cookie.</small></div></li>
            <li><span>03</span><div><strong>Keep evidence bounded</strong><small>Live cases remain unavailable until storage and recovery are ready.</small></div></li>
          </ol>
        </div>

        <OwnerSignIn enabled={enabled} />
      </section>

      <footer className="owner-access-footer">
        <span>ForestProof · private pilot access</span>
        <Link href="/">Explore the public research atlas <span aria-hidden="true">↗</span></Link>
      </footer>
    </div>
  );
}
