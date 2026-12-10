"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

const STORAGE_KEY = "oj_cookie_consent_v1";

export default function CookieConsent() {
  const [visible, setVisible] = useState(false);

  useEffect(() => {
    try {
      if (!localStorage.getItem(STORAGE_KEY)) setVisible(true);
    } catch {
      setVisible(true);
    }
  }, []);

  function save(essentialOnly: boolean) {
    try {
      localStorage.setItem(
        STORAGE_KEY,
        JSON.stringify({
          essential: true,
          analytics: !essentialOnly,
          updated_at: new Date().toISOString(),
        }),
      );
    } catch {
      /* ignore */
    }
    setVisible(false);
  }

  if (!visible) return null;

  return (
    <div className="cookie-banner" role="dialog" aria-label="Cookie consent">
      <p>
        We use essential cookies for sign-in. Optional analytics help us
        improve the product. See our <Link href="/cookies">Cookie Policy</Link>.
      </p>
      <div className="cookie-banner-actions">
        <button type="button" className="btn btn-primary" onClick={() => save(false)}>
          Accept all
        </button>
        <button type="button" className="btn btn-ghost" onClick={() => save(true)}>
          Essential only
        </button>
      </div>
    </div>
  );
}