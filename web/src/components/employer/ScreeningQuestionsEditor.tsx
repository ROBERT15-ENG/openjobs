"use client";

import { templatesForCountry } from "@/lib/screening-templates";

export type DraftQuestion = {
  prompt: string;
  kind: "yes_no" | "choice";
  choices: string;
};

const empty = (): DraftQuestion => ({
  prompt: "",
  kind: "yes_no",
  choices: "",
});

export default function ScreeningQuestionsEditor({
  value,
  onChange,
  employerCountry = "AU",
}: {
  value: DraftQuestion[];
  onChange: (q: DraftQuestion[]) => void;
  employerCountry?: string;
}) {
  const rows = value.length ? value : [empty()];

  function update(i: number, patch: Partial<DraftQuestion>) {
    const next = [...rows];
    next[i] = { ...next[i], ...patch };
    onChange(next.filter((_, idx) => idx < 5));
  }

  function add() {
    if (rows.length >= 5) return;
    onChange([...rows, empty()]);
  }

  return (
    <div className="form-group full">
      <div className="card-title" style={{ marginBottom: "0.75rem" }}>
        Screening questions (optional, max 5)
      </div>
      <p className="apps-muted" style={{ marginBottom: "1rem" }}>
        Transparent knockout filters — no automated scoring. Answers appear on
        apply and in employer filters.
      </p>
      <button
        type="button"
        className="btn btn-ghost btn-sm"
        style={{ marginBottom: "0.75rem" }}
        onClick={() => onChange(templatesForCountry(employerCountry).slice(0, 5))}
      >
        Insert {employerCountry === "KE" ? "Kenya" : "Australia"} templates
      </button>
      {rows.map((q, i) => (
        <div key={i} className="screening-row">
          <input
            className="form-input"
            placeholder="e.g. Do you have working rights in Australia?"
            value={q.prompt}
            onChange={(e) => update(i, { prompt: e.target.value })}
          />
          <select
            className="form-select"
            value={q.kind}
            onChange={(e) =>
              update(i, {
                kind: e.target.value as DraftQuestion["kind"],
              })
            }
          >
            <option value="yes_no">Yes / No</option>
            <option value="choice">Multiple choice</option>
          </select>
          {q.kind === "choice" && (
            <input
              className="form-input"
              placeholder="Choices, comma-separated"
              value={q.choices}
              onChange={(e) => update(i, { choices: e.target.value })}
            />
          )}
          <button
            type="button"
            className="btn btn-ghost btn-sm"
            onClick={() => onChange(rows.filter((_, idx) => idx !== i))}
          >
            Remove
          </button>
        </div>
      ))}
      {rows.length < 5 && (
        <button type="button" className="btn btn-ghost btn-sm" onClick={add}>
          + Add question
        </button>
      )}
    </div>
  );
}