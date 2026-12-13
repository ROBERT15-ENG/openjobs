import { describe, expect, it } from "vitest";
import { mergeCategoryOptions, PRESET_JOB_CATEGORIES } from "./job-categories";

describe("job categories", () => {
  it("includes healthcare preset", () => {
    expect(PRESET_JOB_CATEGORIES).toContain("Healthcare/Nursing");
  });

  it("merges live categories with presets", () => {
    const merged = mergeCategoryOptions(["Custom Category", "Engineering"]);
    expect(merged).toContain("Engineering");
    expect(merged).toContain("Custom Category");
    expect(merged).toContain("Healthcare/Nursing");
  });
});