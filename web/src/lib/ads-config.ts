/** Server-safe AdSense / ads.txt configuration (public env vars only). */

import { isProductionSite } from "./site-env";

export function getAdSenseClientId(): string | null {
  const id = process.env.NEXT_PUBLIC_ADSENSE_CLIENT?.trim();
  if (!id || !/^ca-pub-\d+$/i.test(id)) return null;
  return id;
}

export function getAdSlotId(
  placement: "search" | "job_detail",
): string | null {
  const key =
    placement === "search"
      ? process.env.NEXT_PUBLIC_ADSENSE_SLOT_SEARCH
      : process.env.NEXT_PUBLIC_ADSENSE_SLOT_JOB_DETAIL;
  const slot = key?.trim();
  return slot && /^\d+$/.test(slot) ? slot : null;
}

export function isAdSenseConfigured(): boolean {
  return isProductionSite() && getAdSenseClientId() !== null;
}

/** Whether this placement can attempt a Google ad (prod + client + slot id). */
export function canShowGoogleAd(placement: "search" | "job_detail"): boolean {
  if (!isProductionSite()) return false;
  return (
    getAdSenseClientId() !== null && getAdSlotId(placement) !== null
  );
}

export function getInFeedLayoutKey(): string | null {
  const key = process.env.NEXT_PUBLIC_ADSENSE_LAYOUT_KEY?.trim();
  return key || null;
}

/** Publisher id for ads.txt (`pub-…`), from env or derived from ca-pub client id. */
export function getAdsTxtPublisherId(): string | null {
  if (!isProductionSite()) return null;
  const fromEnv = process.env.ADSENSE_PUBLISHER_ID?.trim();
  if (fromEnv && /^pub-\d+$/i.test(fromEnv)) return fromEnv.toLowerCase();

  const client = getAdSenseClientId();
  if (!client) return null;
  return client.replace(/^ca-/i, "").toLowerCase();
}

export function getAdsTxtExtraLines(): string[] {
  const raw = process.env.ADSENSE_ADS_TXT_EXTRA?.trim();
  if (!raw) return [];
  return raw.split(/\r?\n/).map((l) => l.trim()).filter(Boolean);
}