import { describe, expect, it } from "vitest";
import { parseJobLocation } from "./location";

describe("parseJobLocation", () => {
  it("parses AU colon format with street", () => {
    const p = parseJobLocation("AU: Melbourne: (260 Burwood Rd)");
    expect(p.addressLocality).toBe("Melbourne");
    expect(p.streetAddress).toBe("260 Burwood Rd");
    expect(p.addressCountry).toBe("AU");
  });

  it("parses city and region", () => {
    const p = parseJobLocation("Sydney, NSW");
    expect(p.addressLocality).toBe("Sydney");
    expect(p.addressRegion).toBe("NSW");
  });
});