import Link from "next/link";
import type { Job } from "@/lib/types";

export default function VisaProBadges({
  job,
  proAccess,
  compact,
}: {
  job: Job;
  proAccess: boolean;
  compact?: boolean;
}) {
  const visa = (job.visa_sponsorship ?? "unknown").toLowerCase();
  const hasVisaData =
    visa === "yes" ||
    (job.sponsorship_likelihood != null && job.sponsorship_likelihood >= 0) ||
    Boolean(job.onshore_only);

  if (!hasVisaData) return null;

  if (!proAccess) {
    return (
      <span className={`badge badge-pro-lock${compact ? " badge-pro-lock-sm" : ""}`}>
        Visa sponsorship info: Pro{" "}
        <Link href="/pro" className="pro-lock-cta">
          Start free 14-day trial
        </Link>
      </span>
    );
  }

  return (
    <>
      {visa === "yes" ? (
        <span className="badge badge-visa">Visa sponsorship</span>
      ) : null}
      {job.sponsorship_likelihood != null && job.sponsorship_likelihood >= 0 ? (
        <span className="badge badge-likelihood">
          Sponsorship likelihood {job.sponsorship_likelihood}%
        </span>
      ) : null}
      {job.onshore_only ? (
        <span className="badge badge-onshore">Onshore only</span>
      ) : null}
    </>
  );
}