"use client";

import { useState } from "react";

export default function ProSubscribeButton({ hasPro }: { hasPro: boolean }) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function checkout() {
    setBusy(true);
    setError(null);
    try {
      const res = await fetch("/api/pro/checkout", { method: "POST" });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) {
        setError(data.message ?? data.error ?? "Checkout unavailable");
        return;
      }
      if (data.checkout_url) {
        window.location.href = data.checkout_url;
      }
    } catch {
      setError("Could not reach payments.");
    } finally {
      setBusy(false);
    }
  }

  async function portal() {
    setBusy(true);
    setError(null);
    try {
      const res = await fetch("/api/pro/portal", { method: "POST" });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) {
        setError(data.error ?? "Portal unavailable");
        return;
      }
      if (data.portal_url) window.location.href = data.portal_url;
    } catch {
      setError("Could not open billing portal.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="pro-subscribe-actions">
      {!hasPro ? (
        <button
          type="button"
          className="btn btn-ghost btn-lg"
          disabled={busy}
          onClick={checkout}
        >
          {busy ? "Loading…" : "Subscribe with Stripe"}
        </button>
      ) : (
        <button
          type="button"
          className="btn btn-ghost"
          disabled={busy}
          onClick={portal}
        >
          Manage subscription
        </button>
      )}
      {error && <p className="alert alert-error">{error}</p>}
    </div>
  );
}