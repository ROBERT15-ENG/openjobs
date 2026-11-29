import type { Metadata } from "next";
import { Suspense } from "react";
import ApplicationsWorkspace from "@/components/employer/ApplicationsWorkspace";
import { getEmployerApplications } from "@/lib/employer-api";
import { getToken } from "@/lib/session";

export const metadata: Metadata = { title: "Applications" };

type SP = Record<string, string | string[] | undefined>;

function spToSearch(sp: SP): URLSearchParams {
  const p = new URLSearchParams();
  for (const [k, v] of Object.entries(sp)) {
    const val = Array.isArray(v) ? v[0] : v;
    if (val) p.set(k, val);
  }
  return p;
}

export default async function ApplicationsPage({
  searchParams,
}: {
  searchParams: Promise<SP>;
}) {
  const sp = await searchParams;
  const token = await getToken();
  const data = await getEmployerApplications(token!, spToSearch(sp));

  return (
    <>
      <h1 className="page-title">Applications</h1>
      <p className="page-sub">
        Sort, filter, and move applicants through your hiring stages.
      </p>
      <Suspense>
        <ApplicationsWorkspace
          initial={data.applications}
          stageCounts={data.stage_counts}
          jobs={data.jobs}
        />
      </Suspense>
    </>
  );
}
