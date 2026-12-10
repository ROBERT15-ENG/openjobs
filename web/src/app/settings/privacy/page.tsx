"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";

export default function PrivacySettingsPage() {
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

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

  return (
    <div className="legal-page">
      <h1>Privacy &amp; data</h1>
      <p className="legal-draft-banner" role="note">
        Export or delete your OpenJobs data (APP 12/13 / Kenya data subject rights).
      </p>
      {error && <p className="form-alert error">{error}</p>}
      {message && <p className="form-alert success">{message}</p>}
      <div className="privacy-actions">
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