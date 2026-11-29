import {
  canShowGoogleAd,
  getAdSenseClientId,
  getAdSlotId,
  getInFeedLayoutKey,
} from "@/lib/ads-config";
import AdSlot from "./AdSlot";

type Placement = "search" | "job_detail";

export default function AdSlotServer({ placement }: { placement: Placement }) {
  const googleAllowed = canShowGoogleAd(placement);
  const clientId = googleAllowed ? getAdSenseClientId() : null;
  const slotId = googleAllowed ? getAdSlotId(placement) : null;
  const layoutKey =
    placement === "search" ? getInFeedLayoutKey() : null;

  return (
    <AdSlot
      placement={placement}
      clientId={clientId}
      slotId={slotId}
      layoutKey={layoutKey}
    />
  );
}