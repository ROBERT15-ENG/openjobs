/** Canonical public site origin (no trailing slash). */
export function getSiteUrl(): string {
  const raw =
    process.env.NEXT_PUBLIC_SITE_URL ??
    process.env.NEXT_PUBLIC_APP_URL ??
    process.env.APP_URL ??
    (process.env.NEXT_PUBLIC_VERCEL_URL
      ? `https://${process.env.NEXT_PUBLIC_VERCEL_URL}`
      : "https://openjobs.com.au");
  return raw.replace(/\/$/, "");
}

export function absoluteUrl(path: string): string {
  const p = path.startsWith("/") ? path : `/${path}`;
  return `${getSiteUrl()}${p}`;
}

export function shouldDisallowIndexing(): boolean {
  const flag = process.env.ROBOTS_DISALLOW_ALL?.toLowerCase();
  if (flag === "1" || flag === "true" || flag === "yes") return true;
  if (process.env.FLASK_ENV?.toLowerCase() === "staging") return true;
  const site = getSiteUrl().toLowerCase();
  return site.includes("staging.") || site.startsWith("http://localhost");
}

export function siteRobots() {
  if (shouldDisallowIndexing()) {
    return { index: false, follow: false } as const;
  }
  return { index: true, follow: true } as const;
}

export const DEFAULT_OG_IMAGE = "/icon.svg";