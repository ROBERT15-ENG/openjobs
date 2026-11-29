import type { Metadata } from "next";
import Link from "next/link";

export const metadata: Metadata = {
  title: "Privacy notice (draft)",
  description:
    "Draft privacy notice for OpenJobs — cookies, advertising, and your choices. Pending Compliance review.",
};

export default function PrivacyPage() {
  return (
    <div className="legal-page">
      <p className="legal-draft-badge" role="status">
        DRAFT — pending Compliance review. Do not treat this as final legal
        advice.
      </p>
      <h1>Privacy notice (draft)</h1>
      <p className="legal-lede">
        This placeholder describes how OpenJobs may use cookies and advertising
        technology. Compliance will replace this text before production
        advertising goes live.
      </p>

      <section>
        <h2>Cookies and similar technologies</h2>
        <p>
          OpenJobs uses cookies and similar storage for essential operation (for
          example, keeping you signed in) and, if you consent, for advertising
          and measurement.
        </p>
      </section>

      <section>
        <h2>Google AdSense and third-party advertising</h2>
        <p>
          When enabled on the production site and you choose &quot;Accept&quot; on
          our cookie banner, we may show ads served by Google AdSense. Google and
          its partners may use cookies to deliver and measure ads, including
          interest-based advertising where permitted.
        </p>
        <p>
          Learn how Google uses data:{" "}
          <a
            href="https://policies.google.com/technologies/partner-sites"
            rel="noopener noreferrer"
            target="_blank"
          >
            Google partner sites policy
          </a>
          .
        </p>
      </section>

      <section>
        <h2>Your choices</h2>
        <p>
          You can decline non-essential cookies via &quot;Essential only&quot; on
          our banner. To manage or opt out of personalised Google ads, visit{" "}
          <a
            href="https://adssettings.google.com/"
            rel="noopener noreferrer"
            target="_blank"
          >
            Google Ads Settings
          </a>
          . You can also clear cookies in your browser at any time.
        </p>
      </section>

      <section>
        <h2>Contact</h2>
        <p>
          Questions about privacy:{" "}
          <a href="mailto:jobs@openjobs.com">jobs@openjobs.com</a>.
        </p>
      </section>

      <p className="legal-back">
        <Link href="/">← Back to job search</Link>
      </p>
    </div>
  );
}