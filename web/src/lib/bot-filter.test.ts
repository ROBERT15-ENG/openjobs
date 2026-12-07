import { describe, expect, it } from "vitest";
import { classifyUserAgent } from "./bot-filter";

describe("classifyUserAgent", () => {
  it("blocks GPTBot", () => {
    expect(classifyUserAgent("GPTBot/1.0")).toBe("block");
  });

  it("blocks curl", () => {
    expect(classifyUserAgent("curl/8.5.0")).toBe("block");
  });

  it("allows normal Chrome", () => {
    expect(classifyUserAgent("Mozilla/5.0 Chrome/120.0.0.0")).toBe("allow");
  });

  it("allows OpenJobs Imports", () => {
    expect(classifyUserAgent("OpenJobs Imports/1.0")).toBe("allow");
  });
});