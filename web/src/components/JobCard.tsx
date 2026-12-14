import Link from "next/link";
import type { Job } from "@/lib/types";
import {
  externalApplyUrl,
  EXTERNAL_APPLY_LABEL,
  jobApplyMode,
  UNAVAILABLE_APPLY_NOTE,
} from "@/lib/apply-url";
import { enableInAppApply } from "@/lib/feature-flags";
import { formatPublicLocation } from "@/lib/location";
import {
  WORK_TYPE_BADGE,
  arrangementBadgeClass,
  arrangementLabel,
  formatSalary,
  skillList,
  timeAgo,
  workTypeLabel,
} from "@/lib/format";
import { ClockIcon, MapPinIcon, UsersIcon } from "./icons";
import { rewriteSponsorshipLikelihoodText } from "@/lib/sponsorship-label";
import SaveButton from "./SaveButton";

export default function JobCard({
  job,
  canSave,
  saved,
}: {
  job: Job;
  canSave: boolean;
  saved: boolean;
}) {
  const salary = formatSalary(job);
  const skills = skillList(job).slice(0, 6);
  const workType = workTypeLabel(job.work_type);
  const arrangement = arrangementLabel(job.work_arrangement);
  const publicLocation = formatPublicLocation(job.location);
  const applyMode = jobApplyMode(job);
  const extApply = externalApplyUrl(job);
  const summaryText = job.description
    ? rewriteSponsorshipLikelihoodText(job.description)
    : "";

  return (
    <li>
      <article className="job-card">
        <div className="job-logo" aria-hidden>
          {job.company?.charAt(0).toUpperCase() || "•"}
        </div>

        <div className="job-content">
          <div className="job-top">
            <div>
              <h3 className="job-title">
                <Link href={`/jobs/${job.id}`}>{job.title}</Link>
              </h3>
              <p className="job-company">
                {job.company}
                {publicLocation ? <> · {publicLocation}</> : null}
              </p>
            </div>
            <div className="job-actions">
              {canSave && (enableInAppApply() ? applyMode === "in_app" : true) && (
                <SaveButton jobId={job.id} initialSaved={saved} />
              )}
              {applyMode === "external" && extApply ? (
                <a
                  className="btn-apply"
                  href={extApply}
                  target="_blank"
                  rel="noopener noreferrer"
                >
                  {EXTERNAL_APPLY_LABEL}
                </a>
              ) : applyMode === "unavailable" ? (
                <span className="apply-unavailable" role="note">
                  {UNAVAILABLE_APPLY_NOTE}
                </span>
              ) : (
                <Link className="btn-apply" href={`/jobs/${job.id}`}>
                  Apply
                </Link>
              )}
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
          </div>

          {skills.length > 0 && (
            <div className="job-skills">
              {skills.map((s) => (
                <span key={s} className="skill-tag">
                  {s}
                </span>
              ))}
            </div>
          )}

          {summaryText && <p className="job-summary">{summaryText}</p>}

          <div className="job-footer">
            <div className="job-meta">
              {publicLocation && (
                <span className="job-meta-item">
                  <MapPinIcon /> {publicLocation}
                </span>
              )}
              <span className="job-meta-item">
                <ClockIcon /> {timeAgo(job.created_at)}
              </span>
              {enableInAppApply() ? (
                <span className="job-meta-item">
                  <UsersIcon />{" "}
                  {job.application_count === 1
                    ? "1 applied"
                    : `${job.application_count} applied`}
                </span>
              ) : null}
            </div>
            {salary && <span className="job-salary">{salary}</span>}
          </div>
        </div>
      </article>
    </li>
  );
}