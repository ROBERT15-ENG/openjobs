import type { MetadataRoute } from "next";

function disallowAll(): boolean {
  const flag = process.env.ROBOTS_DISALLOW_ALL?.toLowerCase();
  if (flag === "1" || flag === "true" || flag === "yes") return true;
  if (process.env.FLASK_ENV?.toLowerCase() === "staging") return true;
  const appUrl = (process.env.APP_URL ?? process.env.NEXT_PUBLIC_APP_URL ?? "").toLowerCase();
  return appUrl.includes("staging.") || appUrl.startsWith("http://localhost");
}

const SITE = (process.env.APP_URL ?? process.env.NEXT_PUBLIC_APP_URL ?? "https://openjobs.com.au").replace(/\/$/, "");

export default function robots(): MetadataRoute.Robots {
  if (disallowAll()) {
    return { rules: { userAgent: "*", disallow: "/" } };
  }
  return {
    rules: [
      { userAgent: "*", allow: "/" },
      { userAgent: "GPTBot", disallow: "/" },
      { userAgent: "ChatGPT-User", disallow: "/" },
      { userAgent: "Claude-Web", disallow: "/" },
      { userAgent: "Bytespider", disallow: "/" },
      { userAgent: "Amazonbot", disallow: "/" },
    ],
    sitemap: `${SITE}/sitemap.xml`,
  };
}