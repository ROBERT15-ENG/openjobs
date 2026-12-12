import { describe, expect, it, vi } from "vitest";
import type { Job } from "./types";
import {
  externalApplyUrl,
  jobApplyMode,
  UNAVAILABLE_APPLY_NOTE,
} from "./apply-url";

const baseJob: Job = {
  id: 1,
  title: "Role",
  company: "Co",
  location: "Sydney",
  salary: null,
  salary_min: null,
  salary_max: null,
  salary_currency: null,
  description: "desc",
  category: null,
  work_type: null,
  work_arrangement: null,
  skills: null,
  created_at: "2026-01-01",
  is_active: 1,
  expires_at: null,
  is_featured: 0,
  application_count: 0,
  company_rating: 0,
};

describe("apply-url v1 external-only", () => {
  it("defaults to external or unavailable when in-app apply is off", () => {
    vi.stubEnv("NEXT_PUBLIC_ENABLE_IN_APP_APPLY", "false");
    expect(jobApplyMode({ ...baseJob, apply_url: "https://x.com/j" })).toBe(
      "external",
    );
    expect(jobApplyMode({ ...baseJob, apply_url: "" })).toBe("unavailable");
    expect(jobApplyMode({ ...baseJob })).toBe("unavailable");
  });

  it("allows in-app apply when flag is on and no apply_url", () => {
    vi.stubEnv("NEXT_PUBLIC_ENABLE_IN_APP_APPLY", "true");
    expect(jobApplyMode({ ...baseJob })).toBe("in_app");
    expect(jobApplyMode({ ...baseJob, apply_url: "https://x.com/j" })).toBe(
      "external",
    );
    expect(externalApplyUrl({ ...baseJob, apply_url: "  https://a.test  " })).toBe(
      "https://a.test",
    );
  });

  it("exposes the unavailable listing copy", () => {
    expect(UNAVAILABLE_APPLY_NOTE).toMatch(/unavailable/i);
  });
});