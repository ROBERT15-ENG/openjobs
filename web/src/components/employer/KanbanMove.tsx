"use client";

import { useState } from "react";
import { EMPLOYER_STAGES, stageLabel, type EmployerStage } from "@/lib/application-stages";

export default function KanbanMove({
  current,
  onMove,
}: {
  jobId: number;
  applicationId: number;
  current: EmployerStage;
  onMove: (stage: string) => void;
}) {
  const [busy, setBusy] = useState(false);

  function move(stage: string) {
    if (!stage || stage === current) return;
    setBusy(true);
    try {
      onMove(stage);
    } finally {
      setBusy(false);
    }
  }

  return (
    <select
      className="status-select kanban-move"
      value=""
      disabled={busy}
      onChange={(e) => move(e.target.value)}
      aria-label="Move to stage"
    >
      <option value="">Move…</option>
      {EMPLOYER_STAGES.filter((s) => s !== current).map((s) => (
        <option key={s} value={s}>
          {stageLabel(s)}
        </option>
      ))}
    </select>
  );
}
