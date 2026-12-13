import { enableInAppApply } from "./feature-flags";

export const V1_LOGO_SUB =
  "Australian visa sponsorship jobs — apply on employer sites";

export const V1_SITE_DESCRIPTION =
  "Find Australian visa sponsorship jobs and apply directly on employer careers sites. Browse remote, hybrid, and on-site roles updated daily.";

export const V1_FOOTER_TAG =
  "Visa sponsorship jobs across Australia — apply on employer sites";

export function logoSubtitle(): string {
  return enableInAppApply() ? "AI-Powered Career Platform" : V1_LOGO_SUB;
}

export function heroSubline(total: number, companies: number): string {
  const companyWord = companies === 1 ? "company" : "companies";
  const base = `${total} open roles from ${companies} ${companyWord} across Australia. Updated daily.`;
  return enableInAppApply()
    ? `${base} Powered by AI matching.`
    : `${base} Apply directly on each employer\u2019s careers site.`;
}

export function rootMetadataDescription(): string {
  return enableInAppApply()
    ? "OpenJobs — AI-powered job search for Australia. Browse remote, hybrid and on-site roles from top companies."
    : V1_SITE_DESCRIPTION;
}

export function rootMetadataTitle(): string {
  return enableInAppApply()
    ? "OpenJobs — Find Your Next Role"
    : "Openjobs — Australian Visa Sponsorship Jobs";
}