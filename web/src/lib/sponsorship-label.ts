/** Plain-words sponsorship labels (mirrors scraper/visa_rubric.py; no public scores). */

export const ONSHORE_ONLY_LABEL = "Onshore applicants only";

const SPONSORSHIP_LABEL_BY_SCORE: Record<number, string> = {
  90: "Employer says it sponsors visas",
  75: "Sponsorship offered to eligible candidates",
  60: "Employer says sponsorship may be available",
  40: "Sponsorship only in limited cases",
  20: "No sponsorship mentioned",
  0: "Employer says no sponsorship",
};

export function sponsorshipLikelihoodLabel(
  score: number,
  options?: { onshoreOnly?: boolean },
): string {
  if (options?.onshoreOnly) return ONSHORE_ONLY_LABEL;
  return SPONSORSHIP_LABEL_BY_SCORE[score] ?? "No sponsorship mentioned";
}

export function formatSponsorshipLine(
  score: number,
  options?: { onshoreOnly?: boolean },
): string {
  return `Sponsorship: ${sponsorshipLikelihoodLabel(score, options)}`;
}

/** Remove legacy numeric likelihood lines from description text (client-side safety). */
export function rewriteSponsorshipLikelihoodText(
  text: string,
  options?: { onshoreOnly?: boolean },
): string {
  const onshoreOnly = options?.onshoreOnly ?? false;
  let out = text.replace(
    /^Sponsorship likelihood:\s*(\d+)(?:\/100|%)?\s*$/gim,
    (_, n: string) => formatSponsorshipLine(Number(n), { onshoreOnly }),
  );
  out = out.replace(
    /Our sponsorship likelihood score for this listing is (\d+)\/100 based only on that wording\./gi,
    (_, n: string) => {
      const label = sponsorshipLikelihoodLabel(Number(n), { onshoreOnly });
      return `OpenJobs assigns this listing the sponsorship label "${label}" based only on that wording.`;
    },
  );
  return out;
}