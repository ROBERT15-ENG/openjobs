import { normalizeStage, stageLabel } from "@/lib/application-stages";

export default function StatusBadge({ status }: { status: string }) {
  const stage = normalizeStage(status);
  const key = stage.replace(/[^a-z]/g, "") || "pending";
  return (
    <span className={`status-badge status-${key}`}>{stageLabel(stage)}</span>
  );
}
