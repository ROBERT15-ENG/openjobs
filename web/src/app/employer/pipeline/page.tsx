import type { Metadata } from "next";
import Link from "next/link";
import KanbanBoardView from "@/components/employer/KanbanBoard";
import PipelineJobSelect from "@/components/employer/PipelineJobSelect";
import { EMPLOYER_STAGES } from "@/lib/application-stages";
import { getEmployerDashboard, getKanban } from "@/lib/employer-api";
import { getToken } from "@/lib/session";
import type { KanbanBoard as KanbanBoardData } from "@/lib/types";

export const metadata: Metadata = { title: "Pipeline" };

type SP = Record<string, string | string[] | undefined>;

export default async function PipelinePage({
  searchParams,
}: {
  searchParams: Promise<SP>;
}) {
  const sp = await searchParams;
  const token = await getToken();
  const dash = await getEmployerDashboard(token!);
  const jobs = dash.my_jobs;

  if (jobs.length === 0) {
    return (
      <>
        <h1 className="page-title">Pipeline</h1>
        <p className="page-sub">Move candidates through your hiring stages.</p>
        <div className="empty-state">
          <div className="emoji">📋</div>
          <h3>No jobs yet</h3>
          <p>Post a job first — its applicants will show up here.</p>
          <p style={{ marginTop: "1.5rem" }}>
            <Link className="btn btn-primary" href="/employer/post">
              + Post a Job
            </Link>
          </p>
        </div>
      </>
    );
  }

  const requested = Number(Array.isArray(sp.job) ? sp.job[0] : sp.job);
  const jobId = jobs.some((j) => j.id === requested) ? requested : jobs[0].id;
  const kanban = await getKanban(token!, jobId);
  const emptyBoard = EMPLOYER_STAGES.reduce((acc, s) => {
    acc[s] = [];
    return acc;
  }, {} as KanbanBoardData);
  const board: KanbanBoardData = kanban ?? emptyBoard;
  const stageCounts = EMPLOYER_STAGES.reduce(
    (acc, s) => {
      acc[s] = board[s]?.length ?? 0;
      return acc;
    },
    {} as Record<string, number>,
  );

  return (
    <>
      <h1 className="page-title">Pipeline</h1>
      <p className="page-sub">
        Drag cards between columns or use Move on mobile. Optional emails when
        moving to Interview or Rejected.
      </p>

      <div className="pipeline-bar">
        <span className="form-label" style={{ margin: 0 }}>
          Job
        </span>
        <PipelineJobSelect
          jobs={jobs.map((j) => ({ id: j.id, title: j.title }))}
          selected={jobId}
        />
      </div>

      <KanbanBoardView jobId={jobId} board={board} stageCounts={stageCounts} />
    </>
  );
}
