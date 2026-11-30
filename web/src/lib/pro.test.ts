import { describe, expect, it } from "vitest";
import { resolveProAccess, type ProPublicConfig } from "./pro";
import type { SessionUser } from "./types";

const baseConfig: ProPublicConfig = {
  launch_free: false,
  paywall_start: "2099-01-01",
  stripe_configured: true,
  payments_mode: "live",
  price_label: "A$9.99/month",
  trial_days: 14,
};

describe("resolveProAccess", () => {
  it("grants everyone during launch free window", () => {
    expect(
      resolveProAccess(null, { ...baseConfig, launch_free: true }),
    ).toBe(true);
  });

  it("denies anonymous users after paywall", () => {
    expect(resolveProAccess(null, baseConfig)).toBe(false);
  });

  it("allows pro users", () => {
    const user = {
      id: 1,
      name: "A",
      email: "a@test.com",
      role: "user",
      employer_id: null,
      pro_access: true,
    } as SessionUser & { pro_access: boolean };
    expect(resolveProAccess(user, baseConfig)).toBe(true);
  });

  it("allows admins", () => {
    const admin: SessionUser = {
      id: 2,
      name: "Admin",
      email: "admin@test.com",
      role: "admin",
      employer_id: null,
    };
    expect(resolveProAccess(admin, baseConfig)).toBe(true);
  });
});