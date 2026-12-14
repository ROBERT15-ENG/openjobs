import { describe, expect, it } from "vitest";
import {
  formatSponsorshipLine,
  rewriteSponsorshipLikelihoodText,
  sponsorshipLikelihoodLabel,
} from "./sponsorship-label";

describe("sponsorshipLikelihoodLabel", () => {
  it("maps rubric scores to plain words", () => {
    expect(sponsorshipLikelihoodLabel(75)).toBe(
      "Sponsorship offered to eligible candidates",
    );
    expect(sponsorshipLikelihoodLabel(75, { onshoreOnly: true })).toBe(
      "Onshore applicants only",
    );
  });
});

describe("rewriteSponsorshipLikelihoodText", () => {
  it("strips /100 from descriptions", () => {
    const raw = "Sponsorship likelihood: 60/100\n\nFooter";
    expect(rewriteSponsorshipLikelihoodText(raw)).toContain(
      formatSponsorshipLine(60),
    );
    expect(rewriteSponsorshipLikelihoodText(raw)).not.toMatch(/\/100/);
  });
});