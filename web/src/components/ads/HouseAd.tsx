import Link from "next/link";

type Variant = "in-feed" | "sidebar";

export default function HouseAd({ variant }: { variant: Variant }) {
  const compact = variant === "in-feed";

  return (
    <div
      className={`house-ad${compact ? " house-ad--compact" : ""}`}
      role="complementary"
      aria-labelledby={`house-ad-title-${variant}`}
    >
      <p className="ad-label">Sponsored</p>
      <div className="house-ad-body">
        <p className="house-ad-kicker">Openjobs Pro</p>
        <h3 id={`house-ad-title-${variant}`} className="house-ad-title">
          Find jobs with visa sponsorship
        </h3>
        <p className="house-ad-desc">
          {compact
            ? "Filter roles that offer employer-sponsored visas. Pro is in development — join the waitlist for early access."
            : "Openjobs Pro will help you search roles that advertise visa sponsorship or employer nomination. We are building it now; there is no paid signup yet."}
        </p>
        <Link className="btn btn-primary house-ad-cta" href="/pro">
          Learn about Pro
        </Link>
      </div>
    </div>
  );
}