import type { Job, JobsResponse } from "./types";

/** Server-side only — the browser never talks to Flask directly. */
export const API_BASE = process.env.API_BASE ?? "http://127.0.0.1:5700";

const PUBLIC_CACHE: RequestInit = {
  next: { revalidate: 60 },
};

export function flaskFetch(path: string, init: RequestInit = {}): Promise<Response> {
  const isPublicGet =
    init.method == null || init.method === "GET" || init.method === "HEAD";
  const cache = isPublicGet ? PUBLIC_CACHE : { cache: "no-store" as const };
  return fetch(`${API_BASE}${path}`, { ...cache, ...init });
}

export async function getJobs(params: URLSearchParams): Promise<JobsResponse> {
  const res = await flaskFetch(`/api/jobs?${params.toString()}`);
  if (!res.ok) throw new Error(`GET /api/jobs failed: ${res.status}`);
  return res.json();
}

export type JobFetchResult =
  | { status: "ok"; job: Job }
  | { status: "not_found" }
  | { status: "gone" };

export async function getJob(
  id: number,
  opts?: { includeClosed?: boolean },
): Promise<JobFetchResult> {
  const q = opts?.includeClosed ? "?include_closed=1" : "";
  const res = await flaskFetch(`/api/jobs/${id}${q}`);
  if (res.status === 404) return { status: "not_found" };
  if (res.status === 410) return { status: "gone" };
  if (!res.ok) throw new Error(`GET /api/jobs/${id} failed: ${res.status}`);
  return { status: "ok", job: await res.json() };
}

export type PublicStats = {
  active_jobs: number;
  companies_with_open_roles: number;
  new_this_week: number;
};

export async function getPublicStats(): Promise<PublicStats> {
  const res = await flaskFetch("/api/public/stats");
  if (!res.ok) throw new Error(`GET /api/public/stats failed: ${res.status}`);
  return res.json();
}

export type CompanySummary = {
  name: string;
  open_roles: number;
  sample_location: string | null;
};

export async function getPublicCompanies(): Promise<{
  companies: CompanySummary[];
  total: number;
}> {
  const res = await flaskFetch("/api/public/companies");
  if (!res.ok) throw new Error(`GET /api/public/companies failed: ${res.status}`);
  return res.json();
}

/** All listable jobs for sitemap generation (paginated API). */
export async function getAllListableJobs(): Promise<Job[]> {
  const all: Job[] = [];
  let page = 1;
  for (;;) {
    const data = await getJobs(new URLSearchParams({ page: String(page), limit: "100" }));
    all.push(...data.jobs);
    if (page >= data.pagination.pages) break;
    page += 1;
  }
  return all;
}

/** NOTE: the Flask endpoint trusts a client-supplied user_id (no auth) —
 *  known backend issue. We only ever call it server-side with the id from
 *  the verified session cookie. */
export async function getSavedJobs(userId: number): Promise<Job[]> {
  const res = await flaskFetch(`/api/saved_jobs?user_id=${userId}`, { cache: "no-store" });
  if (!res.ok) throw new Error(`GET /api/saved_jobs failed: ${res.status}`);
  return res.json();
}

export async function getSavedJobIds(userId: number): Promise<number[]> {
  const jobs = await getSavedJobs(userId);
  return jobs.map((j) => j.id);
}

export async function setJobSaved(userId: number, jobId: number, save: boolean): Promise<boolean> {
  const res = await flaskFetch("/api/saved_jobs", {
    method: save ? "POST" : "DELETE",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ user_id: userId, job_id: jobId }),
    cache: "no-store",
  });
  return res.ok;
}