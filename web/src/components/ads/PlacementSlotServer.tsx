import { getActiveSponsor, type SponsorSlot } from "@/lib/sponsors";
import AdSlotServer from "./AdSlotServer";
import SponsorCard from "./SponsorCard";

type AdPlacement = "search" | "job_detail";

const MIN_HEIGHT: Record<AdPlacement, number> = {
  search: 210,
  job_detail: 280,
};

const VARIANT: Record<AdPlacement, "in-feed" | "sidebar"> = {
  search: "in-feed",
  job_detail: "sidebar",
};

export default async function PlacementSlotServer({
  sponsorSlot,
  adPlacement,
  country,
  industry,
}: {
  sponsorSlot: SponsorSlot;
  adPlacement: AdPlacement;
  country?: string;
  industry?: string;
}) {
  const sponsor = await getActiveSponsor(sponsorSlot, { country, industry });
  if (sponsor) {
    return (
      <SponsorCard
        sponsor={sponsor}
        variant={VARIANT[adPlacement]}
        minHeight={MIN_HEIGHT[adPlacement]}
      />
    );
  }
  return <AdSlotServer placement={adPlacement} />;
}