import type { Job } from "./types";
import { absoluteUrl, getSiteUrl } from "./site";
import { inferDatePosted } from "./job-dates";
import { parseJobLocation } from "./location";
import { cleanJobTitle } from "./title";

function employmentType(workType: string | null): string {
  const wt = (workType ?? "full_time").toUpperCase();
  const map: Record<string, string> = {
    FULL_TIME: "FULL_TIME",
    PART_TIME: "PART_TIME",
    CONTRACT: "CONTRACTOR",
    INTERNSHIP: "INTERN",
  };
  return map[wt] ?? "FULL_TIME";
}

function salaryBlock(job: Job) {
  const { salary_min: smin, salary_max: smax, salary_currency: currency } = job;
  if (!smin && !smax) return undefined;
  const cur = currency ?? "AUD";
  if (smin && smax && smin === smax) {
    return {
      "@type": "MonetaryAmount",
      currency: cur,
      value: { "@type": "QuantitativeValue", value: smin, unitText: "YEAR" },
    };
  }
  return {
    "@type": "MonetaryAmount",
    currency: cur,
    value: {
      "@type": "QuantitativeValue",
      unitText: "YEAR",
      ...(smin ? { minValue: smin } : {}),
      ...(smax ? { maxValue: smax } : {}),
    },
  };
}

function locationFields(job: Job) {
  const arrangement = (job.work_arrangement ?? "").replace(/^onsite$/i, "on_site");
  const parsed = parseJobLocation(job.location);
  if (arrangement === "remote") {
    return {
      jobLocationType: "TELECOMMUTE",
      applicantLocationRequirements: { "@type": "Country", name: "Australia" },
    };
  }
  const addr: Record<string, string> = {
    "@type": "PostalAddress",
    addressCountry: parsed.addressCountry ?? "AU",
  };
  if (parsed.addressLocality) addr.addressLocality = parsed.addressLocality;
  if (parsed.addressRegion) addr.addressRegion = parsed.addressRegion;
  if (parsed.streetAddress) addr.streetAddress = parsed.streetAddress;
  else if (job.location && !parsed.addressLocality) addr.addressLocality = job.location;
  return { jobLocation: { "@type": "Place", address: addr } };
}

export function jobPostingJsonLd(job: Job): Record<string, unknown> {
  const url = absoluteUrl(`/jobs/${job.id}`);
  const org: Record<string, string> = { "@type": "Organization", name: job.company };
  if (job.company_logo) {
    org.logo = job.company_logo.startsWith("/")
      ? absoluteUrl(job.company_logo)
      : job.company_logo;
  }

  const datePosted = inferDatePosted(job);
  const validThrough = job.expires_at?.slice(0, 10);

  return {
    "@context": "https://schema.org",
    "@type": "JobPosting",
    title: cleanJobTitle(job.title),
    identifier: { "@type": "PropertyValue", name: "OpenJobs", value: String(job.id) },
    datePosted: datePosted || undefined,
    validThrough: validThrough || undefined,
    employmentType: employmentType(job.work_type),
    hiringOrganization: org,
    description: job.description.slice(0, 5000),
    url,
    baseSalary: salaryBlock(job),
    ...locationFields(job),
  };
}

export function websiteJsonLd(): Record<string, unknown> {
  const url = getSiteUrlOnly();
  return {
    "@context": "https://schema.org",
    "@type": "WebSite",
    url,
    name: "OpenJobs",
    inLanguage: "en-AU",
    potentialAction: {
      "@type": "SearchAction",
      target: `${url}/?q={search_term_string}`,
      "query-input": "required name=search_term_string",
    },
  };
}

export function organizationJsonLd(): Record<string, unknown> {
  const url = getSiteUrlOnly();
  return {
    "@context": "https://schema.org",
    "@type": "Organization",
    name: "OpenJobs",
    url,
    logo: absoluteUrl("/icon.svg"),
  };
}

function getSiteUrlOnly(): string {
  return getSiteUrl();
}