import type { MetadataRoute } from "next";
import { getAllListableJobs } from "@/lib/api";
import { absoluteUrl, getSiteUrl } from "@/lib/site";

export default async function sitemap(): Promise<MetadataRoute.Sitemap> {
  const base = getSiteUrl();
  const staticRoutes: MetadataRoute.Sitemap = [
    { url: absoluteUrl("/"), changeFrequency: "daily", priority: 1 },
    { url: absoluteUrl("/companies"), changeFrequency: "weekly", priority: 0.7 },
  ];

  let jobs: MetadataRoute.Sitemap = [];
  try {
    const rows = await getAllListableJobs();
    jobs = rows.map((job) => ({
      url: absoluteUrl(`/jobs/${job.id}`),
      lastModified: job.posted_at ?? job.created_at,
      changeFrequency: "daily" as const,
      priority: job.is_featured ? 0.9 : 0.7,
    }));
  } catch {
    /* API offline at build — still emit static URLs */
  }

  return [...staticRoutes, ...jobs];
}