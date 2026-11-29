import type { Metadata } from "next";
import ProWaitlistForm from "@/components/pro/ProWaitlistForm";

export const metadata: Metadata = {
  title: "Openjobs Pro",
  description:
    "Openjobs Pro — search jobs that offer visa sponsorship. Coming soon; join the waitlist.",
};

export default function ProPage() {
  return (
    <div className="pro-page">
      <header className="pro-hero">
        <p className="pro-eyebrow">Coming soon</p>
        <h1>Openjobs Pro</h1>
        <p className="pro-lede">
          A dedicated way to find roles that mention visa sponsorship or employer
          nomination — for people moving to Australia, Kenya, and beyond.
        </p>
      </header>

      <section className="pro-card" aria-labelledby="pro-includes">
        <h2 id="pro-includes">What we are building</h2>
        <ul className="pro-list">
          <li>Filters for visa sponsorship and relocation support</li>
          <li>Clear labels on listings when employers publish sponsorship details</li>
          <li>Alerts when new sponsored roles match your profile</li>
        </ul>
        <p className="pro-note">
          Pro is not live yet and does not include payments in this release. Core job
          search on OpenJobs remains free.
        </p>
      </section>

      <section className="pro-card" aria-labelledby="pro-waitlist">
        <h2 id="pro-waitlist">Join the waitlist</h2>
        <p>
          Tell us you are interested and we will email you when Pro is ready for early
          access.
        </p>
        <ProWaitlistForm />
      </section>
    </div>
  );
}