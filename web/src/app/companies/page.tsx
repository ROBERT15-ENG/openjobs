import type { Metadata } from "next";
import Link from "next/link";
import { getPublicCompanies, getPublicStats } from "@/lib/api";
import { absoluteUrl, siteRobots } from "@/lib/site";

export async function generateMetadata(): Promise<Metadata> {
  return {
    title: "Companies hiring on OpenJobs",
    description:
      "Employers with active roles on OpenJobs — Australia's AI-powered job board.",
    alternates: { canonical: absoluteUrl("/companies") },
    robots: siteRobots(),
  };
}

export default async function CompaniesPage() {
  const [{ companies, total }, stats] = await Promise.all([
    getPublicCompanies(),
    getPublicStats(),
  ]);

  return (
    <div className="main-layout" style={{ display: "block", maxWidth: 900, margin: "0 auto" }}>
      <h1>Companies hiring now</h1>
      <p className="muted">
        {stats.companies_with_open_roles}{" "}
        {stats.companies_with_open_roles === 1 ? "company" : "companies"} with{" "}
        {stats.active_jobs} active {stats.active_jobs === 1 ? "role" : "roles"} on OpenJobs.
      </p>
      <ul className="jobs-list" style={{ marginTop: "1.5rem" }}>
        {companies.map((c) => (
          <li key={c.name}>
            <article className="job-card">
              <CompanyRow name={c.name} openRoles={c.open_roles} location={c.sample_location} />
            </article>
          </li>
        ))}
      </ul>
      {total === 0 && (
        <p className="empty-state">No companies with active listings right now.</p>
      )}
    </div>
  );
}

function CompanyRow({
  name,
  openRoles,
  location,
}: {
  name: string;
  openRoles: number;
  location: string | null;
}) {
  return (
    <div className="job-content">
      <h2 className="job-title" style={{ fontSize: "1.1rem" }}>
        <Link href={`/?q=${encodeURIComponent(name)}`}>{name}</Link>
      </h2>
      <p className="job-company">
        {openRoles} open {openRoles === 1 ? "role" : "roles"}
        {location ? <> · {location}</> : null}
      </p>
    </div>
  );
}