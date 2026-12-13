"use client";

import { useState } from "react";

export default function QuickApplyForm({ jobId }: { jobId: number }) {
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState<string | null>(null);

  async function apply() {
    setBusy(true);
    setMsg(null);
    try {
      const res = await fetch(`/api/proxy/apply/${jobId}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({}),
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) {
        setMsg((data.error as string) ?? "Apply failed");
        return;
      }
      setMsg("Application submitted.");
    } catch {
      setMsg("Could not reach the server.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="quick-apply card" style={{ marginTop: "1rem", padding: "1rem" }}>
      <div className="card-title">Apply on OpenJobs</div>
      <button
        type="button"
        className="btn btn-primary"
        disabled={busy}
        onClick={() => void apply()}
      >
        {busy ? "Submitting…" : "Submit application"}
      </button>
      {msg && (
        <p className="notice" style={{ marginTop: "0.75rem" }}>
          {msg}
        </p>
      )}
    </div>
  );
}