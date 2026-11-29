/** Parse free-text job location into schema.org postal fields (no street). */
export function parseJobLocation(location: string | null | undefined): {
  addressLocality?: string;
  addressRegion?: string;
  addressCountry: string;
} {
  const raw = (location ?? "").trim();
  const lower = raw.toLowerCase();
  let addressCountry = "AU";
  if (lower.includes("kenya") || lower.includes("nairobi")) {
    addressCountry = "KE";
  }
  const parts = raw.split(",").map((p) => p.trim()).filter(Boolean);
  const out: {
    addressLocality?: string;
    addressRegion?: string;
    addressCountry: string;
  } = { addressCountry };
  if (parts[0]) out.addressLocality = parts[0];
  if (parts[1]) out.addressRegion = parts[1];
  return out;
}