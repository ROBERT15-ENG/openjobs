import type { Metadata } from "next";
import LegalShell from "@/components/legal/LegalShell";
import Link from "next/link";

export const metadata: Metadata = {
  title: "Terms of Service",
  description: "Draft terms for OpenJobs in Australia and Kenya.",
};

const VERSION = "2026-11-29-au-ke-draft";

export default function TermsPage() {
  return (
    <LegalShell title="Terms of Service" version={VERSION}>
      <p>
        By creating an account you agree to these Terms and our{" "}
        <Link href="/privacy">Privacy Policy</Link>.
      </p>
      <h2>Service</h2>
      <p>
        OpenJobs provides job listings, applications, and optional AI-assisted
        matching. We do not guarantee employment outcomes or visa sponsorship
        accuracy.
      </p>
      <h2>Employers</h2>
      <p>
        Employers must have authority to post roles and handle applicant data
        lawfully. Scraped or aggregated listings must not mislead candidates.
      </p>
      <h2>Liability</h2>
      <p>
        To the extent permitted by Australian Consumer Law and Kenyan law,
        liability is limited as set out in the full terms on the API legal
        template (<code>/terms</code>).
      </p>
    </LegalShell>
  );
}