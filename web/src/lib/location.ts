const STREET_SEGMENT =
  /^\d+\s|[#]\s*\d|\b(street|st\.?|road|rd\.?|avenue|ave\.?|boulevard|blvd\.?|drive|dr\.?|lane|ln\.?|crescent|cres\.?|court|ct\.?|way|highway|hwy\.?|parade|pde\.?)\b/i;

function looksLikeStreet(segment: string): boolean {
  return STREET_SEGMENT.test(segment.trim());
}

/** City, state/region, and country — never a street address. */
export function formatPublicLocation(
  location: string | null | undefined,
): string | null {
  if (location == null) return null;
  const raw = location.trim();
  if (!raw) return location;
  const lower = raw.toLowerCase();
  if (
    lower === "remote" ||
    lower === "work from home" ||
    (lower.includes("remote") && !raw.includes(","))
  ) {
    return raw;
  }
  const parts = raw
    .split(",")
    .map((p) => p.trim())
    .filter(Boolean);
  while (parts.length && looksLikeStreet(parts[0]!)) {
    parts.shift();
  }
  if (!parts.length) return raw;
  return parts.join(", ");
}