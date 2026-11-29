"use client";

import { stageLabel } from "@/lib/application-stages";

export default function StageEmailConfirm({
  stage,
  applicantName,
  onConfirm,
  onCancel,
}: {
  stage: string;
  applicantName: string;
  onConfirm: (sendEmail: boolean) => void;
  onCancel: () => void;
}) {
  const label = stageLabel(stage);
  return (
    <div className="modal-backdrop" role="presentation" onClick={onCancel}>
      <div
        className="modal-card"
        role="dialog"
        aria-labelledby="stage-email-title"
        onClick={(e) => e.stopPropagation()}
      >
        <h3 id="stage-email-title">Move to {label}?</h3>
        <p className="modal-sub">
          Update <strong>{applicantName}</strong> to <strong>{label}</strong>.
          You can optionally send a templated email (off by default).
        </p>
        <div className="modal-actions">
          <button type="button" className="btn btn-ghost" onClick={onCancel}>
            Cancel
          </button>
          <button
            type="button"
            className="btn btn-ghost"
            onClick={() => onConfirm(false)}
          >
            Move without email
          </button>
          <button
            type="button"
            className="btn btn-primary"
            onClick={() => onConfirm(true)}
          >
            Move &amp; send email
          </button>
        </div>
      </div>
    </div>
  );
}