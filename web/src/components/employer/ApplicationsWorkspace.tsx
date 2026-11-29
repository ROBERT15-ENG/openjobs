"use client";

import { useRouter, useSearchParams } from "next/navigation";
import { Fragment, useCallback, useEffect, useMemo, useState } from "react";
import {
  EMPLOYER_STAGES,
  normalizeStage,
  stageLabel,
} from "@/lib/application-stages";
import { timeAgo } from "@/lib/format";
import type { EmployerApplication } from "@/lib/types";
import StageEmailConfirm from "./StageEmailConfirm";
import StatusBadge from "./StatusBadge";

type JobOpt = { id: number; title: string };

const EMAIL_STAGES = new Set(["rejected", "interview"]);

function useFilters() {
  const searchParams = useSearchParams();
  const router = useRouter();
  const set = useCallback(
    (patch: Record<string, string | undefined>) => {
      const p = new URLSearchParams(searchParams.toString());
      for (const [k, v] of Object.entries(patch)) {
        if (v === undefined || v === "" || v === "all") p.delete(k);
        else p.set(k, v);
      }
      router.push(`/employer/applications?${p.toString()}`);
    },
    [router, searchParams],
  );
  return {
    stage: searchParams.get("stage") ?? "all",
    job_id: searchParams.get("job_id") ?? "",
    sort: searchParams.get("sort") ?? "newest",
    q: searchParams.get("q") ?? "",
    location: searchParams.get("location") ?? "",
    visa_needed: searchParams.get("visa_needed") === "1",
    set,
  };
}

export default function ApplicationsWorkspace({
  initial,
  stageCounts,
  jobs,
}: {
  initial: EmployerApplication[];
  stageCounts: Record<string, number>;
  jobs: JobOpt[];
}) {
  const router = useRouter();
  const f = useFilters();
  const [qDraft, setQDraft] = useState(f.q);
  const [locDraft, setLocDraft] = useState(f.location);
  useEffect(() => {
    setQDraft(f.q);
    setLocDraft(f.location);
  }, [f.q, f.location]);
  const [selected, setSelected] = useState<Set<number>>(new Set());
  const [busyId, setBusyId] = useState<number | null>(null);
  const [pendingMove, setPendingMove] = useState<{
    id: number;
    name: string;
    stage: string;
  } | null>(null);
  const [expanded, setExpanded] = useState<number | null>(null);

  const totalNew = useMemo(
    () => initial.filter((a) => a.is_new).length,
    [initial],
  );

  async function patchApp(
    id: number,
    body: Record<string, unknown>,
  ): Promise<boolean> {
    setBusyId(id);
    try {
      const res = await fetch(`/api/proxy/applications/${id}`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
      });
      if (res.ok) {
        router.refresh();
        return true;
      }
      return false;
    } finally {
      setBusyId(null);
    }
  }

  async function applyStage(id: number, stage: string, sendEmail: boolean) {
    await patchApp(id, {
      status: stage,
      send_candidate_email: sendEmail,
      mark_seen: true,
    });
  }

  function onStageSelect(app: EmployerApplication, stage: string) {
    const norm = normalizeStage(app.status);
    if (!stage || stage === norm) return;
    if (EMAIL_STAGES.has(stage)) {
      setPendingMove({
        id: app.id,
        name: app.applicant_name ?? "Applicant",
        stage,
      });
      return;
    }
    void applyStage(app.id, stage, false);
  }

  async function bulkMove(stage: string, sendEmail: boolean) {
    if (selected.size === 0) return;
    await fetch(`/api/proxy/employer/applications/bulk-status`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        application_ids: [...selected],
        status: stage,
        send_candidate_email: sendEmail,
      }),
    });
    setSelected(new Set());
    router.refresh();
  }

  function toggleAll(checked: boolean) {
    setSelected(checked ? new Set(initial.map((a) => a.id)) : new Set());
  }

  return (
    <>
      <div className="stage-counts-bar">
        <button
          type="button"
          className={`stage-count-chip${f.stage === "all" ? " active" : ""}`}
          onClick={() => f.set({ stage: "all" })}
        >
          All
          <span className="stage-count-num">
            {Object.values(stageCounts).reduce((a, b) => a + b, 0)}
          </span>
        </button>
        {EMPLOYER_STAGES.map((st) => (
          <button
            key={st}
            type="button"
            className={`stage-count-chip${f.stage === st ? " active" : ""}`}
            onClick={() => f.set({ stage: st })}
          >
            {stageLabel(st)}
            <span className="stage-count-num">{stageCounts[st] ?? 0}</span>
          </button>
        ))}
        {totalNew > 0 && (
          <span className="apps-new-pill">{totalNew} new</span>
        )}
      </div>

      <div className="apps-filter-bar card" style={{ padding: "1rem" }}>
        <input
          className="form-input"
          placeholder="Search name or email"
          value={qDraft}
          onChange={(e) => setQDraft(e.target.value)}
          onBlur={() => {
            if (qDraft !== f.q) f.set({ q: qDraft });
          }}
          onKeyDown={(e) => {
            if (e.key === "Enter") f.set({ q: qDraft });
          }}
          aria-label="Search applicants"
        />
        <select
          className="form-select"
          value={f.job_id}
          onChange={(e) => f.set({ job_id: e.target.value })}
          aria-label="Filter by job"
        >
          <option value="">All jobs</option>
          {jobs.map((j) => (
            <option key={j.id} value={String(j.id)}>
              {j.title}
            </option>
          ))}
        </select>
        <select
          className="form-select"
          value={f.sort}
          onChange={(e) => f.set({ sort: e.target.value })}
          aria-label="Sort"
        >
          <option value="newest">Newest</option>
          <option value="oldest">Oldest</option>
          <option value="name">Name</option>
        </select>
        <input
          className="form-input"
          placeholder="Location"
          value={locDraft}
          onChange={(e) => setLocDraft(e.target.value)}
          onBlur={() => {
            if (locDraft !== f.location) f.set({ location: locDraft });
          }}
          onKeyDown={(e) => {
            if (e.key === "Enter") f.set({ location: locDraft });
          }}
          aria-label="Filter by location"
        />
        <label className="apps-check-label">
          <input
            type="checkbox"
            checked={f.visa_needed}
            onChange={(e) =>
              f.set({ visa_needed: e.target.checked ? "1" : undefined })
            }
          />
          Visa sponsorship needed
        </label>
        <button
          type="button"
          className="btn btn-ghost btn-sm"
          onClick={async () => {
            await fetch(`/api/proxy/employer/applications/mark-seen`, {
              method: "POST",
              headers: { "Content-Type": "application/json" },
              body: JSON.stringify({}),
            });
            router.refresh();
          }}
        >
          Mark all seen
        </button>
      </div>

      {selected.size > 0 && (
        <div className="bulk-toolbar">
          <span>{selected.size} selected</span>
          <select
            className="form-select"
            defaultValue=""
            aria-label="Bulk move"
            onChange={(e) => {
              const st = e.target.value;
              e.target.value = "";
              if (!st) return;
              if (st === "rejected") {
                void bulkMove(st, false);
              } else {
                void bulkMove(st, false);
              }
            }}
          >
            <option value="">Move to…</option>
            {EMPLOYER_STAGES.map((s) => (
              <option key={s} value={s}>
                {stageLabel(s)}
              </option>
            ))}
          </select>
          <button
            type="button"
            className="btn btn-ghost btn-sm"
            onClick={() => void bulkMove("rejected", false)}
          >
            Reject selected
          </button>
          <button
            type="button"
            className="btn btn-ghost btn-sm"
            onClick={() => setSelected(new Set())}
          >
            Clear
          </button>
        </div>
      )}

      {initial.length === 0 ? (
        <div className="empty-state">
          <div className="emoji">📥</div>
          <h3>No applications match these filters</h3>
          <p>Try widening your search or wait for new applicants.</p>
        </div>
      ) : (
        <div className="card">
          <div className="table-wrap">
            <table className="data-table apps-table">
              <thead>
                <tr>
                  <th>
                    <input
                      type="checkbox"
                      aria-label="Select all"
                      checked={
                        selected.size > 0 && selected.size === initial.length
                      }
                      onChange={(e) => toggleAll(e.target.checked)}
                    />
                  </th>
                  <th>Applicant</th>
                  <th>Job</th>
                  <th>Stage</th>
                  <th>Applied</th>
                  <th>Rating</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {initial.map((a) => {
                  const stage = normalizeStage(a.status);
                  const isOpen = expanded === a.id;
                  return (
                    <Fragment key={a.id}>
                      <tr className={a.is_new ? "apps-row-new" : undefined}>
                        <td>
                          <input
                            type="checkbox"
                            checked={selected.has(a.id)}
                            onChange={(e) => {
                              const next = new Set(selected);
                              if (e.target.checked) next.add(a.id);
                              else next.delete(a.id);
                              setSelected(next);
                            }}
                            aria-label={`Select ${a.applicant_name}`}
                          />
                        </td>
                        <td>
                          {a.is_new && (
                            <span className="apps-new-dot" title="New" />
                          )}
                          <strong>{a.applicant_name ?? "Unknown"}</strong>
                          <div className="apps-muted">
                            {a.applicant_email ?? "—"}
                          </div>
                          {a.visa_needs_sponsorship && (
                            <span className="visa-chip-sm">Visa</span>
                          )}
                        </td>
                        <td>{a.job_title}</td>
                        <td>
                          <StatusBadge status={stage} />
                        </td>
                        <td>{timeAgo(a.applied_at)}</td>
                        <td>
                          <select
                            className="rating-select"
                            value={a.employer_rating ?? ""}
                            disabled={busyId === a.id}
                            onChange={(e) => {
                              const v = e.target.value;
                              void patchApp(a.id, {
                                employer_rating: v ? Number(v) : null,
                                mark_seen: true,
                              });
                            }}
                            aria-label="Star rating"
                          >
                            <option value="">—</option>
                            {[1, 2, 3, 4, 5].map((n) => (
                              <option key={n} value={n}>
                                {n} ★
                              </option>
                            ))}
                          </select>
                        </td>
                        <td>
                          <select
                            className="status-select"
                            value={stage}
                            disabled={busyId === a.id}
                            onChange={(e) => onStageSelect(a, e.target.value)}
                            aria-label={`Stage for ${a.applicant_name}`}
                          >
                            {EMPLOYER_STAGES.map((s) => (
                              <option key={s} value={s}>
                                {stageLabel(s)}
                              </option>
                            ))}
                          </select>
                          <button
                            type="button"
                            className="btn btn-ghost btn-sm"
                            onClick={() =>
                              setExpanded(isOpen ? null : a.id)
                            }
                          >
                            {isOpen ? "Hide" : "Notes"}
                          </button>
                        </td>
                      </tr>
                      {isOpen && (
                        <tr className="apps-notes-row">
                          <td colSpan={7}>
                            <label className="form-label">
                              Private notes (employer only)
                            </label>
                            <textarea
                              className="form-input"
                              rows={3}
                              defaultValue={a.employer_notes ?? ""}
                              onBlur={(e) => {
                                if (e.target.value === (a.employer_notes ?? ""))
                                  return;
                                void patchApp(a.id, {
                                  employer_notes: e.target.value,
                                  mark_seen: true,
                                });
                              }}
                            />
                          </td>
                        </tr>
                      )}
                    </Fragment>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {pendingMove && (
        <StageEmailConfirm
          stage={pendingMove.stage}
          applicantName={pendingMove.name}
          onCancel={() => setPendingMove(null)}
          onConfirm={(send) => {
            void applyStage(pendingMove.id, pendingMove.stage, send).then(
              () => setPendingMove(null),
            );
          }}
        />
      )}
    </>
  );
}