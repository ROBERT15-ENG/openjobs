import type { Metadata } from "next";
import LegalShell from "@/components/legal/LegalShell";

export const metadata: Metadata = {
  title: "Cookie Policy",
  description: "How OpenJobs uses cookies and browser storage.",
};

const VERSION = "2026-11-29-au-ke-draft";

export default function CookiesPage() {
  return (
    <LegalShell title="Cookie & storage policy" version={VERSION}>
      <table className="legal-table">
        <thead>
          <tr>
            <th>Type</th>
            <th>Purpose</th>
            <th>Required?</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td>
              <code>oj_session</code> (httpOnly)
            </td>
            <td>Secure sign-in session for the Next.js frontend</td>
            <td>Yes</td>
          </tr>
          <tr>
            <td>
              <code>oj_cookie_consent_v1</code> (localStorage)
            </td>
            <td>Remembers essential vs analytics cookie choice</td>
            <td>No</td>
          </tr>
          <tr>
            <td>Analytics (e.g. GA4)</td>
            <td>Only if you accept non-essential cookies</td>
            <td>No</td>
          </tr>
        </tbody>
      </table>
      <p>
        Manage choices via the banner on first visit or clear site data in your
        browser.
      </p>
    </LegalShell>
  );
}