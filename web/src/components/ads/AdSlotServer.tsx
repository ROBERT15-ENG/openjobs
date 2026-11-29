import { canShowGoogleAd, getAdSenseClientId, getAdSlotId } from "@/lib/ads-config";
import AdSlot from "./AdSlot";

type Placement = "search" | "job_detail";

export default function AdSlotServer({ placement }: { placement: Placement }) {
  const clientId = getAdSenseClientId();
  const slotId = canShowGoogleAd(placement) ? getAdSlotId(placement) : null;

  return (
    <AdSlot
      placement={placement}
      clientId={clientId}
      slotId={slotId}
    />
  );
}