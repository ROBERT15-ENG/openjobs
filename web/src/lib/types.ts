export type Job = {
  id: number;
  title: string;
  company: string;
  location: string | null;
  salary: string | null;
  salary_min: number | null;
  salary_max: number | null;
  salary_currency: string | null;
  salary_period?: string | null;
  description: string;
  category: string | null;
  work_type: string | null;
  work_arrangement: string | null;
  skills: string | null;
  created_at: string;
  is_active: number;
  expires_at: string | null;
  views?: number;
  view_count?: number;
  is_featured: number;
  featured_until?: string | null;
  featured_active?: boolean;
  visa_sponsorship?: string | null;
  sponsorship_likelihood?: number | null;
  onshore_only?: number | boolean | null;
  apply_url?: string | null;
  application_count: number;
  company_rating: number;
  screening_questions?: ScreeningQuestion[];
};

export type Pagination = {
  page: number;
  limit: number;
  total: number;
  pages: number;
};

export type JobsResponse = {
  jobs: Job[];
  pagination: Pagination;
};

export type SessionUser = {
  id: number;
  name: string;
  email: string;
  role: string;
  employer_id: number | null;
  skills?: string | null;
  phone?: string | null;
  company?: string | null;
  preferred_location?: string | null;
  country?: string | null;
  employer_country?: string | null;
  county?: string | null;
  timezone?: string | null;
  created_at?: string;
  pro_access?: boolean;
  pro_days_left?: number | null;
  pro_status?: string;
  pro_trial_used?: boolean;
};

/* ── Employer side ── */

export type EmployerStats = {
  active_jobs: number;
  total_applicants: number;
  pending: number;
  interviewing: number;
  job_views: number;
};

export type RecentApplication = {
  id: number;
  user_id: number | null;
  job_id: number;
  status: string;
  applied_at: string;
  cover_letter?: string | null;
  cv_link?: string | null;
  job_title: string;
  company: string;
};

export type EmployerDashboard = {
  stats: EmployerStats;
  my_jobs: Job[];
  recent_applications: RecentApplication[];
};

export type EmployerApplication = {
  id: number;
  user_id: number | null;
  job_id: number;
  status: string;
  stage?: string;
  applied_at: string;
  cover_letter?: string | null;
  cv_link?: string | null;
  employer_notes?: string | null;
  employer_rating?: number | null;
  seen_by_employer_at?: string | null;
  is_new?: boolean;
  job_title: string;
  company: string;
  applicant_name: string | null;
  applicant_email: string | null;
  applied_at_local?: string | null;
  visa_status?: string | null;
  visa_needs_sponsorship?: boolean;
  preferred_location?: string | null;
  county?: string | null;
};

export type ScreeningQuestion = {
  id: number;
  job_id: number;
  sort_order: number;
  prompt: string;
  kind: "yes_no" | "choice";
  choices: string[];
};

export type ListPagination = {
  page: number;
  limit: number;
  total: number;
  pages: number;
};

export type EmployerApplicationsResponse = {
  applications: EmployerApplication[];
  stage_counts: Record<string, number>;
  jobs: { id: number; title: string }[];
  pagination: ListPagination;
  matching_total: number;
  screening_questions?: ScreeningQuestion[];
  employer_timezone?: string;
};

export type KanbanResponse = {
  board: KanbanBoard;
  stage_counts: Record<string, number>;
  has_more: Record<string, boolean>;
  limit: number;
};

export {
  EMPLOYER_STAGES as KANBAN_STAGES,
  type EmployerStage as KanbanStage,
} from "@/lib/application-stages";

import type { EmployerStage } from "@/lib/application-stages";

export type KanbanCard = {
  id: number;
  status: string;
  stage?: string;
  applied_at: string;
  cover_letter: string | null;
  applicant_name: string;
  applicant_email: string;
  employer_notes?: string | null;
  employer_rating?: number | null;
  is_new?: boolean;
};

export type KanbanBoard = Record<EmployerStage, KanbanCard[]>;

export type AppNotification = {
  id: number;
  kind: string;
  title: string;
  body: string | null;
  link_url: string | null;
  application_id: number | null;
  read_at: string | null;
  created_at: string;
};
