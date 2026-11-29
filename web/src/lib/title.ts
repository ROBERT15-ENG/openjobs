/** Trim noisy spacing in imported titles, e.g. "Software Engineer ( C#/.Net)". */
export function cleanJobTitle(title: string): string {
  return title
    .replace(/\(\s+/g, "(")
    .replace(/\s+\)/g, ")")
    .replace(/\s{2,}/g, " ")
    .trim();
}