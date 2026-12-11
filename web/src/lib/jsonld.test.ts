import { describe, expect, it } from "vitest";
import { jobPostingJsonLd } from "./jsonld";
import type { Job } from "./types";

const base: Job = {
  id: 42,
  title: "Backend Engineer",
  company: "Acme Pty Ltd",
  location: "Melbourne, VIC",
  salary: null,
  salary_min: 120000,
  salary_max: 150000,
  salary_currency: "AUD",
  description: "Build APIs.",
  category: "Technology",
  work_type: "full_time",
  work_arrangement: "hybrid",
  skills: null,
  created_at: "2026-03-01T10:00:00",
  is_active: 1,
  expires_at: "2026-04-01T00:00:00",
  is_featured: 0,
  application_count: 0,
  company_rating: 0,
  visa_sponsorship: "yes",
};

describe("jobPostingJsonLd", () => {
  it("includes core Google for Jobs fields", () => {
    const ld = jobPostingJsonLd(base);
    expect(ld["@type"]).toBe("JobPosting");
    expect(ld.title).toBe("Backend Engineer");
    expect(ld.datePosted).toBe("2026-03-01");
    expect(ld.validThrough).toBe("2026-04-01");
    expect(ld.employmentType).toBe("FULL_TIME");
    expect(ld.directApply).toBe(true);
    const org = ld.hiringOrganization as { name: string };
    expect(org.name).toBe("Acme Pty Ltd");
    const salary = ld.baseSalary as { currency: string };
    expect(salary.currency).toBe("AUD");
  });

  it("never includes street address", () => {
    const ld = jobPostingJsonLd({
      ...base,
      location: "123 Fake Street, Sydney NSW",
    });
    const place = ld.jobLocation as { address: Record<string, string> };
    expect(place.address.streetAddress).toBeUndefined();
    expect(place.address.addressLocality).toBe("123 Fake Street");
  });

  it("sets directApply false when apply_url is present", () => {
    const ld = jobPostingJsonLd({
      ...base,
      apply_url: "https://employer.example/jobs/1",
    });
    expect(ld.directApply).toBe(false);
  });

  it("marks remote jobs as TELECOMMUTE", () => {
    const ld = jobPostingJsonLd({ ...base, work_arrangement: "remote" });
    expect(ld.jobLocationType).toBe("TELECOMMUTE");
    expect(ld.applicantLocationRequirements).toEqual({
      "@type": "Country",
      name: "Australia",
    });
  });
});