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
      <div className="house-ad-body">
        <p className="house-ad-kicker">Openjobs Pro</p>
        <h3 id={`house-ad-title-${variant}`} className="house-ad-title">
          Coming soon: search roles that mention visa sponsorship
        </h3>
        <p className="house-ad-desc">
          {compact
            ? "We're building filters for listings that mention employer sponsorship or nomination. Pro isn't live yet. Join the waitlist for early access."
            : "We're building filters for listings that mention employer sponsorship or nomination. Pro isn't live yet. Join the waitlist for early access."}
        </p>
        <Link className="btn btn-primary house-ad-cta" href="/pro">
          Learn about Pro
        </Link>
      </div>
    </div>
  );
}