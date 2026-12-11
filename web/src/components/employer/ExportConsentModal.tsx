"use client";

export default function ExportConsentModal({
  isKenya,
  onConfirm,
  onCancel,
}: {
  isKenya: boolean;
  onConfirm: () => void;
  onCancel: () => void;
}) {
  return (
    <div className="modal-backdrop" role="presentation" onClick={onCancel}>
      <div
        className="modal-card"
        role="dialog"
        onClick={(e) => e.stopPropagation()}
      >
        <h3>Export applicants (CSV)</h3>
        <p className="modal-sub">
          This file includes only applications to <strong>your</strong> jobs. No
          CV files are attached.
        </p>
        {isKenya ? (
          <p className="modal-sub">
            <strong>Kenya Data Protection Act 2019:</strong> use this data only
            for recruitment, keep it secure, and delete it when no longer needed
            (typically within 12 months unless your policy requires longer). See{" "}
            <code>docs/COMPLIANCE_KE_DPA.md</code> in the repo.
          </p>
        ) : (
          <p className="modal-sub">
            Use exported data only for recruitment and follow your local privacy
            obligations.
          </p>
        )}
        <div className="modal-actions">
          <button type="button" className="btn btn-ghost" onClick={onCancel}>
            Cancel
          </button>
          <button type="button" className="btn btn-primary" onClick={onConfirm}>
            Download CSV
          </button>
        </div>
      </div>
    </div>
  );
}