import { flaskFetch } from "./api";

export type SponsorSlot =
  | "featured_employer"
  | "search_infeed"
  | "visa_job_banner";

export type PublicSponsor = {
  id: number;
  name: string;
  logo_url: string | null;
  link_url: string;
  tagline: string | null;
  slot_type: SponsorSlot;
  start_date: string | null;
  end_date: string | null;
  active: boolean;
  target_industry: string | null;
  target_country: string | null;
  employer_name: string | null;
};

export async function getActiveSponsor(
  slot: SponsorSlot,
  opts?: { country?: string; industry?: string },
): Promise<PublicSponsor | null> {
  const params = new URLSearchParams({ slot });
  if (opts?.country) params.set("country", opts.country);
  if (opts?.industry) params.set("industry", opts.industry);
  try {
    const res = await flaskFetch(`/api/sponsors?${params.toString()}`);
    if (!res.ok) return null;
    const data = (await res.json()) as { sponsor?: PublicSponsor | null };
    return data.sponsor ?? null;
  } catch {
    return null;
  }
}