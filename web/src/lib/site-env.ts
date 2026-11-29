/** Whether the public site should behave as production (AdSense, ads.txt). */

const PRODUCTION_HOSTS = new Set(["openjobs.com.au", "www.openjobs.com.au"]);

function hostFromUrl(raw: string | undefined): string | null {
  if (!raw?.trim()) return null;
  try {
    return new URL(raw.trim()).hostname.toLowerCase();
  } catch {
    return null;
  }
}

export function isProductionSite(): boolean {
  const siteEnv = process.env.NEXT_PUBLIC_SITE_ENV?.trim().toLowerCase();
  if (siteEnv === "production") return true;
  if (
    siteEnv === "staging" ||
    siteEnv === "development" ||
    siteEnv === "dev"
  ) {
    return false;
  }

  const host =
    hostFromUrl(process.env.NEXT_PUBLIC_SITE_URL) ??
    hostFromUrl(process.env.NEXT_PUBLIC_APP_URL) ??
    hostFromUrl(process.env.APP_URL);

  if (host) return PRODUCTION_HOSTS.has(host);
  return false;
}