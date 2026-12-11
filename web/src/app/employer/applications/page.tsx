import type { Metadata } from "next";
import dynamic from "next/dynamic";
import { Suspense } from "react";
import { getEmployerApplications } from "@/lib/employer-api";
import { employerTimeZone } from "@/lib/locale";
import { getSessionUser, getToken } from "@/lib/session";

const ApplicationsWorkspace = dynamic(
  () => import("@/components/employer/ApplicationsWorkspace"),
  {
    loading: () => <p className="page-sub">Loading applicants…</p>,
    ssr: true,
  },
);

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
  const [token, user] = await Promise.all([getToken(), getSessionUser()]);
  const data = await getEmployerApplications(token!, spToSearch(sp));
  const employerCountry = user?.employer_country ?? user?.country ?? "AU";
  const employerTimezone =
    data.employer_timezone ?? employerTimeZone(employerCountry);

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
          pagination={data.pagination}
          matchingTotal={data.matching_total}
          screeningQuestions={data.screening_questions ?? []}
          employerCountry={employerCountry}
          employerTimezone={employerTimezone}
        />
      </Suspense>
    </>
  );
}
