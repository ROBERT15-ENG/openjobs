import type { Metadata } from "next";
import LegalShell from "@/components/legal/LegalShell";

export const metadata: Metadata = {
  title: "Privacy Policy",
  description:
    "Draft privacy policy for OpenJobs job seekers and employers in Australia and Kenya.",
};

const VERSION = "2026-11-29-au-ke-draft";

export default function PrivacyPage() {
  return (
    <LegalShell title="Privacy Policy" version={VERSION}>
      <p>
        OpenJobs operates a job matching platform for users in{" "}
        <strong>Australia</strong> and <strong>Kenya</strong>. Personal data
        includes account details, CV/resume text, applications, employer
        listings, optional KYC uploads, technical logs, and payment metadata
        handled by Stripe.
      </p>
      <h2>Automated processing &amp; AI</h2>
      <p>
        We use automated tools (including local models via Ollama) to extract
        skills from resumes and score job fit. Scores are advisory; employers
        make hiring decisions. You consent to this processing when uploading a
        CV.
      </p>
      <h2>Cross-border storage</h2>
      <p>
        Production data is stored on a DigitalOcean droplet in{" "}
        <strong>Sydney, Australia</strong>. Kenyan users&apos; data therefore
        leaves Kenya — we rely on contractual safeguards and this policy (see
        Kenya Data Protection Act cross-border rules).
      </p>
      <h2>Your rights</h2>
      <ul>
        <li>Access, correction, deletion — Settings → Privacy &amp; data</li>
        <li>
          Australia: OAIC —{" "}
          <a href="https://www.oaic.gov.au/" rel="noopener noreferrer">
            oaic.gov.au
          </a>
        </li>
        <li>
          Kenya: ODPC —{" "}
          <a href="https://www.odpc.go.ke/" rel="noopener noreferrer">
            odpc.go.ke
          </a>
        </li>
      </ul>
      <p>
        API: <code>GET /api/account/export</code>,{" "}
        <code>DELETE /api/account</code> (authenticated).
      </p>
      <p>
        Full template (Flask): same content as production legal pages on the API
        host at <code>/privacy</code>.
      </p>
    </LegalShell>
  );
}