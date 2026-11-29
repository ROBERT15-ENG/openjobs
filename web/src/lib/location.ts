/** Mirror of job_location.py for JSON-LD in Next.js. */

export type ParsedLocation = {
  addressLocality?: string;
  addressRegion?: string;
  streetAddress?: string;
  addressCountry?: string;
  raw?: string;
};

const AU_COLON =
  /^AU:\s*([^:]+?)(?:\s*:\s*\(([^)]+)\)|\s*,\s*([A-Z]{2,3}))?\s*$/i;

export function parseJobLocation(
  location: string | null | undefined,
  defaultCountry = "AU",
): ParsedLocation {
  const raw = (location ?? "").trim();
  const out: ParsedLocation = { raw };
  if (!raw) {
    out.addressCountry = defaultCountry;
    return out;
  }

  if (/^(remote|work from home|wfh)$/i.test(raw)) return out;

  const m = AU_COLON.exec(raw);
  if (m) {
    const city = m[1]?.trim();
    if (city) out.addressLocality = city;
    if (m[2]) out.streetAddress = m[2].trim();
    if (m[3]) out.addressRegion = m[3].toUpperCase();
    out.addressCountry = defaultCountry;
    return out;
  }

  const paren = /\(([^)]+)\)\s*$/.exec(raw);
  let head = raw;
  if (paren) {
    out.streetAddress = paren[1].trim();
    head = raw.slice(0, paren.index).trim();
  }

  const parts = head.split(",").map((p) => p.trim()).filter(Boolean);
  if (parts.length >= 2) {
    const last = parts[parts.length - 1];
    if (/^[A-Z]{2,3}$/.test(last) || last.length > 3) {
      out.addressRegion = last.length <= 3 ? last : last;
      out.addressLocality = parts[parts.length - 2];
    } else {
      out.addressLocality = parts[0];
    }
  } else if (parts.length === 1) {
    out.addressLocality = parts[0];
  }

  out.addressCountry = defaultCountry;
  return out;
}