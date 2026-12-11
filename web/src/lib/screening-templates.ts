import type { DraftQuestion } from "@/components/employer/ScreeningQuestionsEditor";

const AU: DraftQuestion[] = [
  {
    prompt: "Do you have the right to work in Australia without sponsorship?",
    kind: "yes_no",
    choices: "",
  },
  {
    prompt: "Will you require employer visa sponsorship?",
    kind: "yes_no",
    choices: "",
  },
];

const KE: DraftQuestion[] = [
  {
    prompt: "Are you a Kenyan citizen or hold a valid Kenya work permit?",
    kind: "yes_no",
    choices: "",
  },
  {
    prompt: "Highest qualification level",
    kind: "choice",
    choices: "KCSE, Certificate, Diploma, Degree, Masters, Doctorate",
  },
  {
    prompt: "Professional body registration (if applicable)",
    kind: "choice",
    choices:
      "None / not applicable, NCK (Nursing), ICPAK (Accountants), EBK (Engineers), Other registered body",
  },
  {
    prompt: "County or city you are willing to work in",
    kind: "choice",
    choices:
      "Nairobi, Mombasa, Kisumu, Nakuru, Eldoret, Remote within Kenya, Other",
  },
];

export function templatesForCountry(country: string | undefined): DraftQuestion[] {
  const c = (country ?? "AU").toUpperCase();
  if (c === "KE" || c === "KENYA") return KE.map((t) => ({ ...t }));
  return AU.map((t) => ({ ...t }));
}