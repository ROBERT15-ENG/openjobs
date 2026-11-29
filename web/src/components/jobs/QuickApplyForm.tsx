"use client";

import { useState } from "react";
import type { ScreeningQuestion } from "@/lib/types";

export default function QuickApplyForm({
  jobId,
  questions,
}: {
  jobId: number;
  questions: ScreeningQuestion[];
}) {
  const [answers, setAnswers] = useState<Record<number, string>>({});
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState<string | null>(null);

  async function apply() {
    setBusy(true);
    setMsg(null);
    try {
      const screening_answers = Object.entries(answers).map(([qid, answer]) => ({
        question_id: Number(qid),
        answer,
      }));
      const res = await fetch(`/api/proxy/apply/${jobId}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ screening_answers }),
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) {
        setMsg(data.error ?? "Apply failed");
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
      {questions.map((q) => (
        <div key={q.id} className="form-group">
          <label className="form-label">{q.prompt}</label>
          <select
            className="form-select"
            value={answers[q.id] ?? ""}
            onChange={(e) =>
              setAnswers((prev) => ({ ...prev, [q.id]: e.target.value }))
            }
          >
            <option value="">Select…</option>
            {(q.choices ?? ["yes", "no"]).map((c) => (
              <option key={c} value={c}>
                {c}
              </option>
            ))}
          </select>
        </div>
      ))}
      <button
        type="button"
        className="btn btn-primary"
        disabled={busy}
        onClick={() => void apply()}
      >
        {busy ? "Submitting…" : "Submit application"}
      </button>
      {msg && <p className="notice" style={{ marginTop: "0.75rem" }}>{msg}</p>}
    </div>
  );
}