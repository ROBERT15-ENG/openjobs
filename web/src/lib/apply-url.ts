import type { Job } from "./types";

export function externalApplyUrl(job: Job): string | null {
  const url = job.apply_url?.trim();
  return url ? url : null;
}

export function usesExternalApply(job: Job): boolean {
  return Boolean(externalApplyUrl(job));
}