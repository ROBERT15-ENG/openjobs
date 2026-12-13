import { describe, expect, it } from "vitest";
import { formatPublicLocation } from "./location";

describe("formatPublicLocation", () => {
  it("strips a leading street segment", () => {
    expect(formatPublicLocation("88 Pitt St, Sydney, NSW, Australia")).toBe(
      "Sydney, NSW, Australia",
    );
  });

  it("leaves remote unchanged", () => {
    expect(formatPublicLocation("Remote")).toBe("Remote");
  });
});