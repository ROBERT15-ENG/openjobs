import Link from "next/link";
import type { ProContext } from "@/lib/pro";

export default function ProHeaderChip({ pro }: { pro: ProContext }) {
  if (pro.launch_free) {
    return (
      <span className="pro-chip pro-chip-launch" title="Launch period">
        Pro free for everyone
      </span>
    );
  }
  if (pro.pro_access && pro.pro_days_left != null && pro.pro_days_left > 0) {
    return (
      <Link href="/account" className="pro-chip pro-chip-trial" title="Pro trial">
        Pro trial · {pro.pro_days_left}d left
      </Link>
    );
  }
  if (pro.pro_access && pro.pro_status === "active") {
    return (
      <Link href="/account" className="pro-chip pro-chip-active">
        Pro
      </Link>
    );
  }
  return (
    <Link href="/pro" className="pro-chip pro-chip-upsell">
      OpenJobs Pro
    </Link>
  );
}