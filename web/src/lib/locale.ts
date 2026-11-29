import type { Job } from "./types";

export function employerTimeZone(country: string | null | undefined): string {
  const c = (country ?? "AU").toUpperCase();
  if (c === "KE" || c === "KENYA") return "Africa/Nairobi";
  if (c.startsWith("AU")) return "Australia/Sydney";
  return "UTC";
}

export function formatMoney(
  amount: number,
  currency: string,
  period: "monthly" | "annual" = "annual",
): string {
  const compact = amount.toLocaleString("en-KE", { maximumFractionDigits: 0 });
  const suffix = period === "monthly" ? " / month" : " / year";
  return `${currency} ${compact}${suffix}`;
}

export function formatSalaryJob(job: Job): string | null {
  if (job.salary) return job.salary;
  const cur = job.salary_currency ?? "AUD";
  const period = (job as Job & { salary_period?: string }).salary_period === "monthly"
    ? "monthly"
    : "annual";
  let smin = job.salary_min;
  let smax = job.salary_max;
  if (period === "monthly" && smin) smin = Math.round(smin / 12);
  if (period === "monthly" && smax) smax = Math.round(smax / 12);
  if (smin && smax) return `${formatMoney(smin, cur, period)} – ${formatMoney(smax, cur, period)}`;
  if (smin) return `${formatMoney(smin, cur, period)}+`;
  if (smax) return `Up to ${formatMoney(smax, cur, period)}`;
  return null;
}

export function formatEmployerDate(iso: string, timeZone: string): string {
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return "";
  return d.toLocaleString("en-GB", {
    timeZone,
    day: "numeric",
    month: "short",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}