import { getActiveSponsor } from "@/lib/sponsors";
import SponsorCard from "./SponsorCard";

export default async function FeaturedEmployerSlot({
  country,
  industry,
}: {
  country?: string;
  industry?: string;
}) {
  const sponsor = await getActiveSponsor("featured_employer", {
    country,
    industry,
  });
  if (!sponsor) return null;

  return (
    <section className="featured-employer-slot" aria-label="Featured employer">
      <SponsorCard sponsor={sponsor} variant="featured_employer" />
    </section>
  );
}