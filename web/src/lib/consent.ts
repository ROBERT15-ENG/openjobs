export const CONSENT_STORAGE_KEY = "oj_ad_consent";

export type ConsentChoice = "granted" | "rejected";

export const CONSENT_GRANTED_EVENT = "oj-consent-granted";

export function readStoredConsent(): ConsentChoice | null {
  if (typeof window === "undefined") return null;
  const v = localStorage.getItem(CONSENT_STORAGE_KEY);
  if (v === "granted" || v === "rejected") return v;
  return null;
}

export function updateGoogleConsent(granted: boolean): void {
  if (typeof window === "undefined") return;
  const gtag = (
    window as Window & { gtag?: (...args: unknown[]) => void }
  ).gtag;
  if (!gtag) return;
  const state = granted ? "granted" : "denied";
  gtag("consent", "update", {
    ad_storage: state,
    ad_user_data: state,
    ad_personalization: state,
    analytics_storage: state,
  });
}