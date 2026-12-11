import type { Metadata } from "next";
import Link from "next/link";
import ProTrialButton from "@/components/ProTrialButton";
import { buildProContext } from "@/lib/pro";
import { getSessionUser } from "@/lib/session";
import { defaultPriceLabel } from "@/lib/pro";
import ProSubscribeButton from "@/components/ProSubscribeButton";

export const metadata: Metadata = {
  title: "OpenJobs Pro — Visa sponsorship tools",
  description:
    "Visa sponsorship filter, likelihood scores, onshore badges, and sponsorship-only job alerts.",
};

export default async function ProPage() {
  const user = await getSessionUser();
  const pro = await buildProContext(user);
  const price = pro.price_label || defaultPriceLabel();
  const paymentsCopy =
    pro.payments_mode === "coming_soon"
      ? "Payments coming soon"
      : pro.payments_mode === "launch_free"
        ? "Everyone has Pro free until launch"
        : price;

  return (
    <article className="pro-page">
      <h1>OpenJobs Pro</h1>
      <p className="pro-lede">
        Job search, listings, and apply stay <strong>free</strong> for everyone.
        Pro unlocks structured visa tools: sponsorship filter, employer
        likelihood scores, onshore-only labels, and sponsorship-only email
        alerts. Job descriptions (including employer text) stay public for SEO
        and Google for Jobs.
      </p>

      <ul className="pro-feature-list">
        <li>Visa sponsorship filter on search</li>
        <li>Sponsorship likelihood % badges on listings</li>
        <li>Onshore-only role labels</li>
        <li>Email alerts limited to sponsorship jobs</li>
      </ul>

      <div className="pro-plan-card">
        <h2>Pro seeker</h2>
        <p className="pro-price">{paymentsCopy}</p>
        {pro.launch_free ? (
          <p className="pro-note">
            Launch window: all Pro features are free until{" "}
            {pro.paywall_start ?? "paywall start"} (env{" "}
            <code>PRO_PAYWALL_START</code>).
          </p>
        ) : (
          <>
            <ProTrialButton
              loggedIn={Boolean(user)}
              trialUsed={Boolean(user?.pro_trial_used)}
            />
            {pro.payments_mode === "live" && user && (
              <ProSubscribeButton hasPro={pro.pro_access} />
            )}
            {pro.payments_mode === "coming_soon" && (
              <p className="pro-note">Payments coming soon — trial still available.</p>
            )}
          </>
        )}
      </div>

      <section className="pro-legal">
        <h2>Terms &amp; privacy</h2>
        <ul>
          <li>
            <Link href="/terms">Terms of service (DRAFT — Compliance review)</Link>
          </li>
          <li>
            <Link href="/cancellation">Cancellation policy (DRAFT)</Link>
          </li>
          <li>
            <Link href="/refunds">Refund policy (DRAFT)</Link>
          </li>
          <li>
            <Link href="/privacy">Privacy policy</Link>
          </li>
        </ul>
        <p className="pro-acl">
          Australian Consumer Law: nothing in these draft policies limits your
          non-excludable statutory rights as a consumer in Australia.
        </p>
      </section>
    </article>
  );
}