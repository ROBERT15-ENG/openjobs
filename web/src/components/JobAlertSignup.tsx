"use client";

import { useSearchParams } from "next/navigation";
import { useState, type FormEvent } from "react";

export default function JobAlertSignup({
  defaultKeywords = "",
  defaultLocation = "",
  defaultCategory = "",
  defaultVisa = "",
}: {
  defaultKeywords?: string;
  defaultLocation?: string;
  defaultCategory?: string;
  defaultVisa?: string;
}) {
  const sp = useSearchParams();
  const [email, setEmail] = useState("");
  const [frequency, setFrequency] = useState<"daily" | "weekly">("weekly");
  const [visaOnly, setVisaOnly] = useState(defaultVisa === "yes");
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const keywords = defaultKeywords || sp.get("q") || "";
  const location = defaultLocation || sp.get("location") || "";
  const category = defaultCategory || sp.get("category") || "";

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    setMessage(null);
    setError(null);
    setBusy(true);
    try {
      const res = await fetch("/api/proxy/search-alerts", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          email: email.trim(),
          keywords,
          location,
          category,
          frequency,
          visa_sponsorship: visaOnly ? "yes" : undefined,
        }),
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) {
        setError(data.error ?? "Could not save alert.");
        return;
      }
      setMessage(data.message ?? "Check your email to confirm.");
      setEmail("");
    } catch {
      setError("Could not reach the server.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="alert-signup-card" aria-labelledby="alert-signup-title">
      <h2 id="alert-signup-title">Email me matching jobs</h2>
      <p className="alert-signup-sub">
        Save this search — daily or weekly. We only store your email and filters
        (AU/KE privacy). Confirm via the link we send you.
      </p>
      <form className="alert-signup-form" onSubmit={onSubmit}>
        <label className="sr-only" htmlFor="alert-email">
          Email
        </label>
        <input
          id="alert-email"
          type="email"
          required
          autoComplete="email"
          placeholder="you@example.com"
          value={email}
          onChange={(ev) => setEmail(ev.target.value)}
          className="alert-signup-input"
        />
        <select
          aria-label="Alert frequency"
          value={frequency}
          onChange={(ev) =>
            setFrequency(ev.target.value as "daily" | "weekly")
          }
          className="alert-signup-select"
        >
          <option value="weekly">Weekly</option>
          <option value="daily">Daily</option>
        </select>
        <label className="filter-check alert-signup-check">
          <input
            type="checkbox"
            checked={visaOnly}
            onChange={(ev) => setVisaOnly(ev.target.checked)}
          />
          <span>Visa sponsorship only</span>
        </label>
        <button type="submit" className="btn btn-primary" disabled={busy}>
          {busy ? "Saving…" : "Create alert"}
        </button>
      </form>
      {message && <p className="alert alert-success">{message}</p>}
      {error && <p className="alert alert-error">{error}</p>}
    </section>
  );
}