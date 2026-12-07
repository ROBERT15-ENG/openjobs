/**
 * Edge-safe bot UA checks (mirrors anti_scrape.py). DNS verification stays on Flask.
 */

const DISALLOWED = [
  "gptbot",
  "chatgpt-user",
  "oai-searchbot",
  "ccbot",
  "claudebot",
  "anthropic-ai",
  "google-extended",
  "perplexitybot",
  "bytespider",
  "amazonbot",
  "applebot-extended",
  "meta-externalagent",
  "diffbot",
  "imagesiftbot",
  "omgilibot",
  "dataforseobot",
  "ahrefsbot",
  "semrushbot",
  "mj12bot",
];

const SCRAPERS = [
  "python-requests",
  "python-urllib",
  "curl/",
  "wget/",
  "scrapy",
  "httpx/",
  "go-http-client",
  "node-fetch",
  "axios/",
  "headlesschrome",
  "puppeteer",
  "playwright",
];

const ALLOWLIST_UA = (process.env.SCRAPE_ALLOWLIST_UA || "OpenJobs Imports,OpenJobs-Internal")
  .split(",")
  .map((s) => s.trim().toLowerCase())
  .filter(Boolean);

const SEARCH_ENGINE_MARKERS = ["googlebot", "bingbot", "duckduckbot", "applebot"];

export type BotDecision = "allow" | "block";

export function classifyUserAgent(userAgent: string | null): BotDecision {
  const ua = userAgent || "";
  const lower = ua.toLowerCase();
  if (!lower.trim()) return "block";
  for (const m of ALLOWLIST_UA) {
    if (lower.includes(m)) return "allow";
  }
  for (const m of SEARCH_ENGINE_MARKERS) {
    if (lower.includes(m)) return "allow";
  }
  for (const token of DISALLOWED) {
    if (lower.includes(token)) return "block";
  }
  for (const token of SCRAPERS) {
    if (lower.includes(token)) return "block";
  }
  return "allow";
}