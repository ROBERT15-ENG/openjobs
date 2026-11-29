import type { Job } from "./types";
import { absoluteUrl } from "./site";
import { parseJobLocation } from "./location";
import { usesExternalApply } from "./apply-url";

const EMPLOYMENT: Record<string, string> = {
  full_time: "FULL_TIME",
  part_time: "PART_TIME",
  contract: "CONTRACTOR",
  internship: "INTERN",
  temporary: "TEMPORARY",
};

function employmentType(workType: string | null): string {
  return EMPLOYMENT[(workType ?? "full_time").toLowerCase()] ?? "FULL_TIME";
}

function salaryBlock(job: Job) {
  const { salary_min: smin, salary_max: smax, salary_currency: cur } = job;
  if (!smin && !smax) return undefined;
  return {
    "@type": "MonetaryAmount",
    currency: cur ?? "AUD",
    value: {
      "@type": "QuantitativeValue",
      unitText: "YEAR",
      ...(smin ? { minValue: smin } : {}),
      ...(smax ? { maxValue: smax } : {}),
    },
  };
}

function locationFields(job: Job): Record<string, unknown> {
  const arrangement = (job.work_arrangement ?? "").replace(/^onsite$/i, "on_site");
  const parsed = parseJobLocation(job.location);
  const address = {
    "@type": "PostalAddress",
    addressCountry: parsed.addressCountry,
    ...(parsed.addressLocality ? { addressLocality: parsed.addressLocality } : {}),
    ...(parsed.addressRegion ? { addressRegion: parsed.addressRegion } : {}),
  };

  if (arrangement === "remote") {
    return {
      jobLocationType: "TELECOMMUTE",
      applicantLocationRequirements: { "@type": "Country", name: "Australia" },
      ...(job.location
        ? { jobLocation: { "@type": "Place", address } }
        : {}),
    };
  }
  return { jobLocation: { "@type": "Place", address } };
}

export function jobPostingJsonLd(job: Job): Record<string, unknown> {
  const url = absoluteUrl(`/jobs/${job.id}`);
  const validThrough = job.expires_at?.slice(0, 10);

  const salary = salaryBlock(job);
  return {
    "@context": "https://schema.org",
    "@type": "JobPosting",
    title: job.title,
    identifier: {
      "@type": "PropertyValue",
      name: "OpenJobs",
      value: String(job.id),
    },
    datePosted: job.created_at.slice(0, 10),
    ...(validThrough ? { validThrough } : {}),
    employmentType: employmentType(job.work_type),
    hiringOrganization: { "@type": "Organization", name: job.company },
    description: job.description.slice(0, 5000),
    url,
    directApply: !usesExternalApply(job),
    ...(salary ? { baseSalary: salary } : {}),
    ...locationFields(job),
  };
}