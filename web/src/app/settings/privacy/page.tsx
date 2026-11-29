"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";

const DEFAULT_PRIVACY_EMAIL = "privacy@openjobs.com.au";

export default function PrivacySettingsPage() {
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [privacyEmail, setPrivacyEmail] = useState(DEFAULT_PRIVACY_EMAIL);
  const [marketingConsent, setMarketingConsent] = useState(false);
  const [aiMatchingEnabled, setAiMatchingEnabled] = useState(true);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    fetch("/api/legal/contact")
      .then((r) => r.json())
      .then((data) => {
        if (data.privacy_email) setPrivacyEmail(data.privacy_email);
      })
      .catch(() => {});
    fetch("/api/session/me")
      .then((r) => (r.ok ? r.json() : null))
      .then((data) => {
        const u = data?.user;
        if (!u) return;
        setMarketingConsent(!!u.marketing_consent);
        setAiMatchingEnabled(u.ai_matching_enabled !== 0 && u.ai_matching_enabled !== false);
      })
      .catch(() => {});
  }, []);

  async function savePrivacyPrefs(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    setMessage(null);
    try {
      const res = await fetch("/api/account/privacy", {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          marketing_consent: marketingConsent,
          ai_matching_enabled: aiMatchingEnabled,
        }),
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) {
        setError(data.error ?? "Could not save preferences.");
        return;
      }
      setMessage("Privacy preferences saved.");
    } catch {
      setError("Could not reach the server.");
    } finally {
      setBusy(false);
    }
  }

  async function exportData() {
    setBusy(true);
    setError(null);
    setMessage(null);
    try {
      const res = await fetch("/api/account/export");
      const data = await res.json().catch(() => ({}));
      if (!res.ok) {
        setError(data.error ?? "Export failed — are you signed in?");
        return;
      }
      const blob = new Blob([JSON.stringify(data, null, 2)], {
        type: "application/json",
      });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = "openjobs-export.json";
      a.click();
      URL.revokeObjectURL(url);
      setMessage("Download started.");
    } catch {
      setError("Could not reach the server.");
    } finally {
      setBusy(false);
    }
  }

  async function deleteAccount(e: React.FormEvent) {
    e.preventDefault();
    if (!window.confirm("Delete your account permanently? This cannot be undone.")) {
      return;
    }
    setBusy(true);
    setError(null);
    setMessage(null);
    try {
      const res = await fetch("/api/account", {
        method: "DELETE",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ confirm: true, email }),
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) {
        setError(data.error ?? "Deletion failed.");
        return;
      }
      setMessage("Account deleted.");
      router.push("/");
      router.refresh();
    } catch {
      setError("Could not reach the server.");
    } finally {
      setBusy(false);
    }
  }

  const reviewMail = `mailto:${privacyEmail}?subject=${encodeURIComponent(
    "OpenJobs — human review or objection (AI matching)"
  )}`;

  return (
    <div className="legal-page">
      <h1>Privacy &amp; data</h1>
      <p className="legal-draft-banner" role="note">
        Export or delete your data, control marketing and AI job matching, and
        contact us for human review (APP 1.7–1.9 / Kenya DPA s.35).
      </p>
      {error && <p className="form-alert error">{error}</p>}
      {message && <p className="form-alert success">{message}</p>}

      <form className="auth-card" onSubmit={savePrivacyPrefs}>
        <h2>Preferences</h2>
        <div className="field" style={{ marginBottom: "0.75rem" }}>
          <label className="checkbox-row">
            <input
              type="checkbox"
              checked={marketingConsent}
              onChange={(e) => setMarketingConsent(e.target.checked)}
            />
            Send me marketing email about OpenJobs
          </label>
        </div>
        <div className="field" style={{ marginBottom: "1rem" }}>
          <label className="checkbox-row">
            <input
              type="checkbox"
              checked={aiMatchingEnabled}
              onChange={(e) => setAiMatchingEnabled(e.target.checked)}
            />
            Use AI matching on my CV (Ollama on our server). When off, we still
            store your CV and rank jobs by skill overlap only.
          </label>
        </div>
        <button type="submit" className="btn btn-primary" disabled={busy}>
          Save preferences
        </button>
      </form>

      <div className="auth-card" style={{ marginTop: "1.5rem" }}>
        <h2>Human review or objection</h2>
        <p className="hint">
          To object to AI-assisted processing, request meaningful information
          about the logic, or ask for human review of a recommendation, email{" "}
          <a href={reviewMail}>{privacyEmail}</a> or use the button below (opens
          your mail app).
        </p>
        <a className="btn btn-ghost" href={reviewMail}>
          Email privacy team
        </a>
      </div>

      <div className="privacy-actions" style={{ marginTop: "1.5rem" }}>
        <button
          type="button"
          className="btn btn-primary"
          disabled={busy}
          onClick={exportData}
        >
          Download my data (JSON)
        </button>
      </div>
      <form className="auth-card" onSubmit={deleteAccount} style={{ marginTop: "2rem" }}>
        <h2>Delete account</h2>
        <p className="hint">
          Type your email to confirm. Applications you submitted may be retained in
          anonymised form where employers require records.
        </p>
        <div className="field">
          <label htmlFor="confirm-email">Email</label>
          <input
            id="confirm-email"
            type="email"
            required
            value={email}
            onChange={(e) => setEmail(e.target.value)}
          />
        </div>
        <button type="submit" className="btn btn-ghost" disabled={busy}>
          Delete my account
        </button>
      </form>
      <p className="auth-alt">
        <Link href="/privacy">Privacy Policy</Link>
      </p>
    </div>
  );
}