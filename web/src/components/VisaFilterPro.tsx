"use client";

import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";

export default function VisaFilterPro({ proAccess }: { proAccess: boolean }) {
  const router = useRouter();
  const sp = useSearchParams();
  const visa = sp.get("visa") ?? "";

  function toggle() {
    const params = new URLSearchParams(sp.toString());
    if (visa === "yes") params.delete("visa");
    else params.set("visa", "yes");
    params.delete("page");
    const qs = params.toString();
    router.push(qs ? `/?${qs}` : "/");
  }

  if (!proAccess) {
    return (
      <div className="filter-card filter-pro-lock">
        <h3>Visa sponsorship</h3>
        <p className="filter-pro-copy">
          Sponsorship filter is a Pro feature. Job listings stay free — we only
          gate structured badges and this filter.
        </p>
        <span className="badge badge-pro-lock">
          Visa sponsorship info: Pro{" "}
          <Link href="/pro" className="pro-lock-cta">
            Start free 14-day trial
          </Link>
        </span>
      </div>
    );
  }

  return (
    <div className="filter-card">
      <h3>Visa sponsorship</h3>
      <div className="filter-check-group">
        <label className="filter-check">
          <input
            type="checkbox"
            checked={visa === "yes"}
            onChange={toggle}
          />
          <span>Sponsorship available</span>
        </label>
      </div>
    </div>
  );
}