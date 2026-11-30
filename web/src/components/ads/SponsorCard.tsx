"use client";

import Image from "next/image";
import { useEffect, useRef } from "react";
import type { PublicSponsor } from "@/lib/sponsors";

type Variant = "featured_employer" | "in-feed" | "sidebar";

async function trackSponsor(sponsorId: number, event: "impression" | "click") {
  try {
    await fetch("/api/sponsors/track", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ sponsor_id: sponsorId, event }),
      keepalive: event === "click",
    });
  } catch {
    /* metrics are best-effort */
  }
}

export default function SponsorCard({
  sponsor,
  variant,
  minHeight,
}: {
  sponsor: PublicSponsor;
  variant: Variant;
  minHeight?: number;
}) {
  const impressed = useRef(false);

  useEffect(() => {
    if (impressed.current) return;
    impressed.current = true;
    void trackSponsor(sponsor.id, "impression");
  }, [sponsor.id]);

  const onClick = () => {
    void trackSponsor(sponsor.id, "click");
  };

  const initial = sponsor.name.charAt(0).toUpperCase();

  return (
    <div className={`sponsor-card sponsor-card--${variant}`} style={{ minHeight }}>
      <p className="ad-label">Sponsored</p>
      <a
        className="sponsor-card-inner"
        href={sponsor.link_url}
        rel="sponsored noopener"
        target="_blank"
        onClick={onClick}
      >
        <div className="sponsor-logo" aria-hidden>
          {sponsor.logo_url ? (
            <Image
              src={sponsor.logo_url}
              alt=""
              width={56}
              height={56}
              className="sponsor-logo-img"
              unoptimized
            />
          ) : (
            <span>{initial}</span>
          )}
        </div>
        <div className="sponsor-copy">
          <p className="sponsor-name">{sponsor.name}</p>
          {sponsor.tagline ? (
            <p className="sponsor-tagline">{sponsor.tagline}</p>
          ) : null}
        </div>
        <span className="sponsor-cta">Learn more →</span>
      </a>
    </div>
  );
}