import type { Job } from "./types";

const ISO_DATE = /\b(20\d{2}-\d{2}-\d{2})\b/;
const POSTED_EN =
  /posted(?:\s+on)?\s+(\d{1,2}\s+\w+\s+20\d{2}|\w+\s+\d{1,2},?\s+20\d{2})/i;

function monthParse(s: string): string | null {
  const t = s.trim();
  const tries = [
    (d: string) => new Date(d),
    (d: string) => new Date(d.replace(/(\w+) (\d+)/, "$2 $1")),
  ];
  for (const fn of tries) {
    const d = fn(t);
    if (!Number.isNaN(d.getTime())) return d.toISOString().slice(0, 10);
  }
  return null;
}

/** ISO date for display and schema.org datePosted. */
export function inferDatePosted(job: Job): string {
  if (job.date_posted && job.date_posted.length >= 10) return job.date_posted.slice(0, 10);
  if (job.posted_at && job.posted_at.length >= 10) return job.posted_at.slice(0, 10);

  for (const field of [job.search_summary, job.description] as const) {
    const text = field ?? "";
    const iso = ISO_DATE.exec(text);
    if (iso) return iso[1];
    const en = POSTED_EN.exec(text);
    if (en) {
      const p = monthParse(en[1]);
      if (p) return p;
    }
  }

  return job.created_at?.slice(0, 10) ?? "";
}

export function formatPostedLabel(iso: string): string {
  if (!iso) return "Date not listed";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  return d.toLocaleDateString("en-AU", {
    day: "numeric",
    month: "short",
    year: "numeric",
  });
}