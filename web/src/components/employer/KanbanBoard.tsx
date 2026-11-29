"use client";

import { useRouter } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import {
  EMPLOYER_STAGES,
  normalizeStage,
  stageLabel,
  type EmployerStage,
} from "@/lib/application-stages";
import { timeAgo } from "@/lib/format";
import type { KanbanBoard as Board, KanbanCard } from "@/lib/types";
import KanbanMove from "./KanbanMove";
import StageEmailConfirm from "./StageEmailConfirm";

const EMAIL_STAGES = new Set(["rejected", "interview"]);

export default function KanbanBoard({
  jobId,
  board,
  stageCounts,
  hasMore,
  limit,
}: {
  jobId: number;
  board: Board;
  stageCounts: Record<string, number>;
  hasMore: Record<string, boolean>;
  limit: number;
}) {
  const router = useRouter();
  const [localBoard, setLocalBoard] = useState(board);
  const [loadingStage, setLoadingStage] = useState<string | null>(null);
  useEffect(() => {
    setLocalBoard(board);
  }, [board]);
  const [dragId, setDragId] = useState<number | null>(null);
  const [pending, setPending] = useState<{
    card: KanbanCard;
    stage: EmployerStage;
  } | null>(null);

  const move = useCallback(
    async (applicationId: number, stage: string, sendEmail: boolean) => {
      await fetch(`/api/proxy/kanban/${jobId}/move`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          application_id: applicationId,
          stage,
          send_candidate_email: sendEmail,
        }),
      });
      router.refresh();
    },
    [jobId, router],
  );

  function requestMove(card: KanbanCard, stage: EmployerStage) {
    const current = normalizeStage(card.status);
    if (stage === current) return;
    if (EMAIL_STAGES.has(stage)) {
      setPending({ card, stage });
      return;
    }
    void move(card.id, stage, false);
  }

  async function onDrop(stage: EmployerStage) {
    if (dragId == null) return;
    let card: KanbanCard | undefined;
    for (const st of EMPLOYER_STAGES) {
      card = localBoard[st]?.find((c) => c.id === dragId);
      if (card) break;
    }
    setDragId(null);
    if (!card) return;
    requestMove(card, stage);
  }

  async function loadMore(stage: EmployerStage) {
    setLoadingStage(stage);
    try {
      const offsets: Record<string, number> = {};
      for (const st of EMPLOYER_STAGES) {
        offsets[st] = localBoard[st]?.length ?? 0;
      }
      const res = await fetch(
        `/api/proxy/kanban/${jobId}?limit=${limit}&offsets=${encodeURIComponent(JSON.stringify(offsets))}`,
      );
      const data = await res.json();
      if (res.ok && data.board?.[stage]) {
        setLocalBoard((prev) => ({
          ...prev,
          [stage]: [...(prev[stage] ?? []), ...data.board[stage]],
        }));
      }
    } finally {
      setLoadingStage(null);
    }
  }

  return (
    <>
      <div className="stage-counts-bar kanban-counts">
        {EMPLOYER_STAGES.map((st) => (
          <span key={st} className="stage-count-chip readonly">
            <span className={`kanban-dot dot-${st}`} />
            {stageLabel(st)}
            <span className="stage-count-num">{stageCounts[st] ?? 0}</span>
          </span>
        ))}
      </div>

      <div className="kanban-board">
        {EMPLOYER_STAGES.map((stage) => {
          const cards = localBoard[stage] ?? [];
          return (
            <div
              key={stage}
              className="kanban-col"
              onDragOver={(e) => e.preventDefault()}
              onDrop={() => void onDrop(stage)}
            >
              <div className="kanban-col-head">
                <span className={`kanban-dot dot-${stage}`} />
                {stageLabel(stage)}
                <span className="kanban-count">
                  {cards.length}
                  {stageCounts[stage] != null ? ` / ${stageCounts[stage]}` : ""}
                </span>
              </div>
              {cards.map((card) => (
                <div
                  key={card.id}
                  className={`kanban-card${card.is_new ? " kanban-card-new" : ""}`}
                  draggable
                  onDragStart={() => setDragId(card.id)}
                  onDragEnd={() => setDragId(null)}
                >
                  {card.is_new && (
                    <span className="kanban-new-badge">New</span>
                  )}
                  <div className="kanban-name">{card.applicant_name}</div>
                  <div className="kanban-email">{card.applicant_email}</div>
                  {card.employer_rating != null && (
                    <div className="kanban-rating">
                      {"★".repeat(card.employer_rating)}
                    </div>
                  )}
                  <div className="kanban-foot">
                    <span>{timeAgo(card.applied_at)}</span>
                    <KanbanMove
                      jobId={jobId}
                      applicationId={card.id}
                      current={stage}
                      onMove={(st) => requestMove(card, st as EmployerStage)}
                    />
                  </div>
                </div>
              ))}
              {hasMore[stage] && (
                <button
                  type="button"
                  className="btn btn-ghost btn-sm kanban-load-more"
                  disabled={loadingStage === stage}
                  onClick={() => void loadMore(stage)}
                >
                  {loadingStage === stage ? "Loading…" : "Load more"}
                </button>
              )}
            </div>
          );
        })}
      </div>

      {pending && (
        <StageEmailConfirm
          stage={pending.stage}
          applicantName={pending.card.applicant_name}
          onCancel={() => setPending(null)}
          onConfirm={(send) => {
            void move(pending.card.id, pending.stage, send).then(() =>
              setPending(null),
            );
          }}
        />
      )}
    </>
  );
}