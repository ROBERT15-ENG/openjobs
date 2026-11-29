import { flaskFetch } from "./api";
import type {
  AppNotification,
  EmployerApplicationsResponse,
  EmployerDashboard,
  KanbanResponse,
} from "./types";

/** Server-side fetchers for the employer surface. All require the
 *  session Bearer token — Flask enforces ownership per employer_id. */

function authed(token: string): HeadersInit {
  return { Authorization: `Bearer ${token}` };
}

export async function getEmployerDashboard(
  token: string,
): Promise<EmployerDashboard> {
  const res = await flaskFetch("/api/employer/dashboard", {
    headers: authed(token),
  });
  if (!res.ok) throw new Error(`GET /api/employer/dashboard ${res.status}`);
  return res.json();
}

export async function getEmployerApplications(
  token: string,
  search?: URLSearchParams,
): Promise<EmployerApplicationsResponse> {
  const qs = search?.toString();
  const path = qs
    ? `/api/employer/applications?${qs}`
    : "/api/employer/applications";
  const res = await flaskFetch(path, {
    headers: authed(token),
  });
  if (!res.ok) throw new Error(`GET /api/employer/applications ${res.status}`);
  const data = await res.json();
  return {
    applications: data.applications ?? [],
    stage_counts: data.stage_counts ?? {},
    jobs: data.jobs ?? [],
    pagination: data.pagination ?? { page: 1, limit: 25, total: 0, pages: 0 },
    matching_total: data.matching_total ?? 0,
    screening_questions: data.screening_questions ?? [],
  };
}

export async function getEmployerNotifications(
  token: string,
): Promise<AppNotification[]> {
  const res = await flaskFetch("/api/notifications?limit=50", {
    headers: authed(token),
  });
  if (!res.ok) throw new Error(`GET /api/notifications ${res.status}`);
  const data = await res.json();
  return data.notifications ?? [];
}

export async function getNotificationUnreadCount(
  token: string,
): Promise<number> {
  const res = await flaskFetch("/api/notifications/unread-count", {
    headers: authed(token),
  });
  if (!res.ok) return 0;
  const data = await res.json();
  return data.unread ?? 0;
}

export async function getKanban(
  token: string,
  jobId: number,
  search?: URLSearchParams,
): Promise<KanbanResponse | null> {
  const qs = search?.toString();
  const path = qs ? `/api/kanban/${jobId}?${qs}` : `/api/kanban/${jobId}`;
  const res = await flaskFetch(path, {
    headers: authed(token),
  });
  if (res.status === 404) return null;
  if (!res.ok) throw new Error(`GET /api/kanban/${jobId} ${res.status}`);
  const data = await res.json();
  return {
    board: data.board,
    stage_counts: data.stage_counts ?? {},
    has_more: data.has_more ?? {},
    limit: data.limit ?? 25,
  };
}
