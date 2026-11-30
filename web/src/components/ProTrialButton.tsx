"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";

export default function ProTrialButton({
  loggedIn,
  trialUsed,
  label = "Start free 14-day trial",
}: {
  loggedIn: boolean;
  trialUsed: boolean;
  label?: string;
}) {
  const router = useRouter();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function startTrial() {
    if (!loggedIn) {
      router.push("/register");
      return;
    }
    if (trialUsed) {
      router.push("/pro");
      return;
    }
    setBusy(true);
    setError(null);
    try {
      const res = await fetch("/api/pro/trial", { method: "POST" });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) {
        setError(data.error ?? "Could not start trial");
        return;
      }
      router.refresh();
    } catch {
      setError("Could not reach the server.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <hgroup>
      <button
        type="button"
        className="btn btn-primary btn-lg"
        disabled={busy}
        onClick={startTrial}
      >
        {busy ? "Starting…" : label}
      </button>
      {error && <p className="alert alert-error">{error}</p>}
    </hgroup>
  );
}