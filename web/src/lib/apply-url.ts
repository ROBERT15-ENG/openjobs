import type { Job } from "./types";
import { enableInAppApply } from "./feature-flags";

export const UNAVAILABLE_APPLY_NOTE =
  "No direct employer link for this listing — check the employer's careers page.";

export const EXTERNAL_APPLY_LABEL = "Apply on company site ↗";

export function externalApplyUrl(job: Job): string | null {
  const url = job.apply_url?.trim();
  return url ? url : null;
}

/** How the job card / detail page should present apply actions. */
export type JobApplyMode = "external" | "unavailable" | "in_app";

export function jobApplyMode(job: Job): JobApplyMode {
  const url = externalApplyUrl(job);
  if (!enableInAppApply()) {
    return url ? "external" : "unavailable";
  }
  return url ? "external" : "in_app";
}

export function usesExternalApply(job: Job): boolean {
  return jobApplyMode(job) === "external";
}