import { afterEach, describe, expect, it, vi } from "vitest";
import { absoluteUrl, getSiteUrl, shouldDisallowIndexing } from "./site";

describe("site URL", () => {
  afterEach(() => {
    vi.unstubAllEnvs();
  });

  it("reads NEXT_PUBLIC_SITE_URL", () => {
    vi.stubEnv("NEXT_PUBLIC_SITE_URL", "https://staging.openjobs.com.au/");
    expect(getSiteUrl()).toBe("https://staging.openjobs.com.au");
    expect(absoluteUrl("/jobs/1")).toBe("https://staging.openjobs.com.au/jobs/1");
  });

  it("detects staging indexing block", () => {
    vi.stubEnv("NEXT_PUBLIC_SITE_URL", "https://staging.openjobs.com.au");
    vi.stubEnv("FLASK_ENV", "staging");
    expect(shouldDisallowIndexing()).toBe(true);
  });
});