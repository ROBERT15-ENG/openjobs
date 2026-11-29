import type { Metadata } from "next";
import Link from "next/link";
import LegalShell from "@/components/legal/LegalShell";

export const metadata: Metadata = {
  title: "Privacy Policy",
  description:
    "Privacy policy for OpenJobs job seekers and employers in Australia and Kenya.",
};

const VERSION = "2026-11-29-au-ke-draft";
const CONTACT_EMAIL =
  process.env.LEGAL_PRIVACY_EMAIL ?? "privacy@openjobs.com.au";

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

      <h2 id="ai">Automated processing &amp; AI</h2>
      <p>
        When you upload a CV and confirm AI matching, we use computer programs
        to read your resume and to suggest jobs that may fit you.
      </p>
      <p>
        <strong>Personal information used.</strong> These programs may use: the
        text of your CV (including skills, work history, education, and any
        contact details or other information you included in the file); skills
        stored on your profile; and, for each job compared, the title, company,
        location, listed skills, and description.
      </p>
      <p>
        <strong>Kinds of decisions these programs make or assist.</strong>
      </p>
      <ul>
        <li>Extract skills from your CV and save them to your profile.</li>
        <li>
          Score and rank job listings against your CV, and show you a short list
          of recommended jobs (up to four on your dashboard, or up to twenty on
          our recommendations feed). If you have uploaded a CV, each listing gets
          a 0–100 estimate of skill fit. If you have not, jobs are ranked by how
          many of your profile skills they list. We first look for overlapping
          skills (including common abbreviations, such as JS for JavaScript). If
          the overlap is only partial, a local language model (Ollama) may
          re-score that listing and add a short comment on fit.
        </li>
        <li>
          These tools do <strong>not</strong> automatically hire you, reject an
          application, or move you through an employer&apos;s hiring stages.
          Employers review applications and decide those outcomes themselves.
        </li>
      </ul>
      <p>
        <strong>What is automated.</strong> The ranking of recommended jobs shown
        to you is generated automatically. Hiring and similar decisions about
        applications are made by the employer, not by our software acting alone.
      </p>
      <p>
        <strong>Your rights and choices.</strong> You should not be subject to a
        decision based solely on automated processing that has a legal or
        similarly significant effect on you (Kenya Data Protection Act s.35). To
        ask for more meaningful information about the logic involved, object to
        this processing, or request a human review, email{" "}
        <a href={`mailto:${CONTACT_EMAIL}`}>{CONTACT_EMAIL}</a>. You can turn off
        AI matching at any time in your account&apos;s privacy settings. Opting
        out does not, by itself, delete your account or withdraw an application
        already sent to an employer.
      </p>
      <p>
        <strong>Where this runs.</strong> Matching is configured to use Ollama on
        a local address (by default on the same server as the site). We do not
        currently send your CV to a third-party cloud AI provider. If we change
        provider or location, we will update this policy.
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
        <li>
          Access, correction, deletion —{" "}
          <Link href="/settings/privacy">Privacy &amp; data</Link>
        </li>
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