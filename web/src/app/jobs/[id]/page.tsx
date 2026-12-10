import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import JsonLd from "@/components/JsonLd";
import SaveButton from "@/components/SaveButton";
import {
  CalendarIcon,
  ClockIcon,
  MapPinIcon,
  UsersIcon,
} from "@/components/icons";
import { getJob, getSavedJobIds } from "@/lib/api";
import {
  WORK_TYPE_BADGE,
  arrangementBadgeClass,
  arrangementLabel,
  formatSalary,
  skillList,
  workTypeLabel,
} from "@/lib/format";
import { formatPostedLabel, inferDatePosted } from "@/lib/job-dates";
import { jobPostingJsonLd } from "@/lib/jsonld";
import { getSessionUser } from "@/lib/session";
import { absoluteUrl, DEFAULT_OG_IMAGE, siteRobots } from "@/lib/site";
import { cleanJobTitle } from "@/lib/title";

const LEGACY_BASE =
  process.env.NEXT_PUBLIC_LEGACY_BASE ?? "http://localhost:5700";

type Params = Promise<{ id: string }>;

export async function generateMetadata({
  params,
}: {
  params: Params;
}): Promise<Metadata> {
  const { id } = await params;
  const jobId = Number(id);
  if (!Number.isInteger(jobId) || jobId <= 0) return { title: "Job not found" };
  const result = await getJob(jobId);
  if (result.status !== "ok") return { title: "Job not found", robots: siteRobots() };

  const job = result.job;
  const title = cleanJobTitle(job.title);
  const description = job.description.slice(0, 160);
  const url = absoluteUrl(`/jobs/${job.id}`);

  return {
    title: `${title} at ${job.company}`,
    description,
    alternates: { canonical: url },
    robots: siteRobots(),
    openGraph: {
      title: `${title} at ${job.company}`,
      description,
      url,
      type: "article",
      locale: "en_AU",
      images: [{ url: DEFAULT_OG_IMAGE }],
    },
    twitter: { card: "summary_large_image", description },
  };
}

export default async function JobPage({ params }: { params: Params }) {
  const { id } = await params;
  const jobId = Number(id);
  if (!Number.isInteger(jobId) || jobId <= 0) notFound();

  const [result, user] = await Promise.all([getJob(jobId), getSessionUser()]);
  if (result.status === "not_found" || result.status === "gone") notFound();
  const job = result.job;

  const saved = user ? (await getSavedJobIds(user.id)).includes(jobId) : false;
  const salary = formatSalary(job);
  const skills = skillList(job);
  const workType = workTypeLabel(job.work_type);
  const arrangement = arrangementLabel(job.work_arrangement);
  const postedLabel = formatPostedLabel(inferDatePosted(job));
  const displayTitle = cleanJobTitle(job.title);

  return (
    <article className="job-detail">
      <JsonLd data={jobPostingJsonLd(job)} />
      <Link href="/" className="back-link">
        ← All jobs
      </Link>

      <div className="detail-head">
        <div className="detail-logo" aria-hidden>
          {job.company?.charAt(0).toUpperCase() || "•"}
        </div>
        <div>
          <h1>{displayTitle}</h1>
          <p className="detail-company">
            <strong>{job.company}</strong>
            {job.location ? <> · {job.location}</> : null}
          </p>
        </div>
      </div>

      <div className="badges">
        {job.is_featured ? (
          <span className="badge badge-featured">★ Featured</span>
        ) : null}
        {arrangement && (
          <span className={`badge ${arrangementBadgeClass(job.work_arrangement)}`}>
            {arrangement}
          </span>
        )}
        {workType && (
          <span
            className={`badge ${WORK_TYPE_BADGE[job.work_type ?? ""] ?? ""}`}
          >
            {workType}
          </span>
        )}
        {job.category && <span className="badge">{job.category}</span>}
      </div>

      <div className="detail-actions">
        <a
          className="btn btn-primary btn-lg"
          href={`${LEGACY_BASE}/job?id=${job.id}`}
        >
          Apply for this role
        </a>
        {user ? (
          <SaveButton jobId={job.id} initialSaved={saved} />
        ) : (
          <Link className="btn btn-ghost" href="/login">
            Log in to save
          </Link>
        )}
        {salary && <span className="job-salary">{salary}</span>}
      </div>

      <div className="detail-card">
        <div className="detail-meta">
          {job.location && (
            <span className="job-meta-item">
              <MapPinIcon size={15} /> {job.location}
            </span>
          )}
          <span className="job-meta-item">
            <ClockIcon size={15} /> Posted {postedLabel}
          </span>
          <span className="job-meta-item">
            <UsersIcon size={15} />{" "}
            {job.application_count === 1
              ? "1 applicant"
              : `${job.application_count} applicants`}
          </span>
          {job.expires_at && (
            <span className="job-meta-item">
              <CalendarIcon size={15} /> Closes{" "}
              {new Date(job.expires_at).toLocaleDateString("en-AU", {
                day: "numeric",
                month: "short",
                year: "numeric",
              })}
            </span>
          )}
        </div>

        <section className="detail-section">
          <h2>About this role</h2>
          <div className="job-desc">{job.description}</div>
        </section>

        {skills.length > 0 && (
          <section className="detail-section">
            <h2>Skills</h2>
            <div className="detail-skills">
              {skills.map((s) => (
                <span key={s} className="skill-tag">
                  {s}
                </span>
              ))}
            </div>
          </section>
        )}
      </div>
    </article>
  );
}