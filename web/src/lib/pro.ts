import { flaskFetch } from "./api";
import type { SessionUser } from "./types";

export type ProPublicConfig = {
  launch_free: boolean;
  paywall_start: string | null;
  stripe_configured: boolean;
  payments_mode: "launch_free" | "live" | "coming_soon";
  price_label: string;
  trial_days: number;
};

export type ProContext = ProPublicConfig & {
  pro_access: boolean;
  pro_days_left: number | null;
  pro_status?: string;
};

export async function fetchProConfig(): Promise<ProPublicConfig> {
  const res = await flaskFetch("/api/pro/config");
  if (!res.ok) {
    return {
      launch_free: true,
      paywall_start: null,
      stripe_configured: false,
      payments_mode: "coming_soon",
      price_label:
        process.env.NEXT_PUBLIC_PRO_PRICE_LABEL ?? "A$9.99/month",
      trial_days: 14,
    };
  }
  return res.json();
}

/** UI gating — structured visa badges/filters only; job description stays public for SEO. */
export function resolveProAccess(
  user: SessionUser | null,
  config: ProPublicConfig,
): boolean {
  if (config.launch_free) return true;
  if (user?.role === "admin") return true;
  return Boolean((user as SessionUser & { pro_access?: boolean })?.pro_access);
}

export async function buildProContext(
  user: SessionUser | null,
): Promise<ProContext> {
  const config = await fetchProConfig();
  const u = user as SessionUser & {
    pro_access?: boolean;
    pro_days_left?: number | null;
    pro_status?: string;
  };
  return {
    ...config,
    pro_access: resolveProAccess(user, config),
    pro_days_left: u?.pro_days_left ?? null,
    pro_status: u?.pro_status,
  };
}

export function defaultPriceLabel(): string {
  return process.env.NEXT_PUBLIC_PRO_PRICE_LABEL ?? "A$9.99/month";
}