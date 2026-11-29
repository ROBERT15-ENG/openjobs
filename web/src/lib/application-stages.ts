/** Employer pipeline stages — same keys as API `applications.status`. */
export const EMPLOYER_STAGES = [
  "pending",
  "reviewing",
  "shortlisted",
  "interview",
  "offer",
  "hired",
  "rejected",
] as const;

export type EmployerStage = (typeof EMPLOYER_STAGES)[number];

export const STAGE_LABELS: Record<string, string> = {
  pending: "New",
  reviewing: "Reviewing",
  shortlisted: "Shortlisted",
  interview: "Interview",
  offer: "Offer",
  hired: "Hired",
  rejected: "Rejected",
  withdrawn: "Withdrawn",
  applied: "New",
  screening: "Reviewing",
};

export function normalizeStage(status: string | null | undefined): EmployerStage | "withdrawn" {
  const s = (status ?? "pending").toLowerCase();
  if (s === "applied" || s === "new") return "pending";
  if (s === "screening") return "reviewing";
  if ((EMPLOYER_STAGES as readonly string[]).includes(s)) return s as EmployerStage;
  if (s === "withdrawn") return "withdrawn";
  return "pending";
}

export function stageLabel(status: string): string {
  return STAGE_LABELS[status] ?? status.charAt(0).toUpperCase() + status.slice(1);
}

/** @deprecated use EMPLOYER_STAGES */
export const KANBAN_STAGES = EMPLOYER_STAGES;
export type KanbanStage = EmployerStage;