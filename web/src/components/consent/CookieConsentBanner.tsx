"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import {
  CONSENT_GRANTED_EVENT,
  CONSENT_STORAGE_KEY,
  readStoredConsent,
  updateGoogleConsent,
} from "@/lib/consent";

export default function CookieConsentBanner() {
  const [visible, setVisible] = useState(false);

  useEffect(() => {
    setVisible(readStoredConsent() === null);
  }, []);

  function persist(choice: "granted" | "rejected") {
    localStorage.setItem(CONSENT_STORAGE_KEY, choice);
    updateGoogleConsent(choice === "granted");
    setVisible(false);
    if (choice === "granted") {
      window.dispatchEvent(new CustomEvent(CONSENT_GRANTED_EVENT));
    }
  }

  if (!visible) return null;

  return (
    <div className="cookie-banner" role="region" aria-label="Cookie consent">
      <div className="cookie-banner-inner">
        <p className="cookie-banner-text">
          We use cookies for essential site operation and, if you allow, for
          advertising through Google. See our{" "}
          <Link href="/privacy" onClick={(e) => e.stopPropagation()}>
            Privacy notice (draft)
          </Link>
          .
        </p>
        <div className="cookie-banner-actions">
          <button
            type="button"
            className="btn btn-ghost"
            onClick={() => persist("rejected")}
          >
            Essential only
          </button>
          <button
            type="button"
            className="btn btn-primary"
            onClick={() => persist("granted")}
          >
            Accept
          </button>
        </div>
      </div>
    </div>
  );
}