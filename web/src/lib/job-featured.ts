import type { Job } from "./types";

export function isJobFeatured(job: Job): boolean {
  if (job.featured_active != null) return job.featured_active;
  if (!job.is_featured) return false;
  if (job.featured_until) {
    return job.featured_until > new Date().toISOString();
  }
  return true;
}