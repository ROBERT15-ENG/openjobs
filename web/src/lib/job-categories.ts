/** Preset categories for employer JobForm — existing tech list plus industry verticals. */
export const PRESET_JOB_CATEGORIES = [
  "Software Development",
  "Engineering",
  "Design",
  "DevOps / Sysadmin",
  "Fintech",
  "Technology",
  "Sales",
  "Marketing",
  "Data Science",
  "Data",
  "Product",
  "General",
  "Healthcare/Nursing",
  "Aged Care",
  "Education/Academic",
  "Science/Research",
  "Hospitality",
  "Mining",
  "Trades",
  "Manufacturing/Meat processing",
  "Construction",
  "Transport/Logistics",
  "Agriculture",
  "Retail",
  "Admin/Office",
] as const;

/** Preset list plus any categories seen in live jobs (for filters). */
export function mergeCategoryOptions(live: string[]): string[] {
  const seen = new Set<string>();
  const out: string[] = [];
  for (const c of [...PRESET_JOB_CATEGORIES, ...live]) {
    const t = (c ?? "").trim();
    if (!t || seen.has(t)) continue;
    seen.add(t);
    out.push(t);
  }
  return out.sort((a, b) => a.localeCompare(b));
}