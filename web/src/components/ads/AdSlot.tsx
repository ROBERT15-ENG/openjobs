"use client";

import { useEffect, useId, useRef, useState } from "react";
import {
  CONSENT_GRANTED_EVENT,
  readStoredConsent,
} from "@/lib/consent";
import HouseAd from "./HouseAd";

declare global {
  interface Window {
    adsbygoogle?: Record<string, unknown>[];
  }
}

type Placement = "search" | "job_detail";

const MIN_HEIGHT: Record<Placement, number> = {
  search: 210,
  job_detail: 280,
};

type Props = {
  placement: Placement;
  clientId: string | null;
  slotId: string | null;
  layoutKey: string | null;
};

function loadAdSenseScript(clientId: string): Promise<void> {
  if (typeof document === "undefined") return Promise.resolve();
  const existing = document.getElementById(
    "openjobs-adsense-script",
  ) as HTMLScriptElement | null;
  if (existing) {
    return existing.dataset.loaded === "1"
      ? Promise.resolve()
      : new Promise((resolve) => {
          existing.addEventListener("load", () => resolve(), { once: true });
        });
  }
  return new Promise((resolve, reject) => {
    const s = document.createElement("script");
    s.id = "openjobs-adsense-script";
    s.async = true;
    s.crossOrigin = "anonymous";
    s.src = `https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=${encodeURIComponent(clientId)}`;
    s.onload = () => {
      s.dataset.loaded = "1";
      resolve();
    };
    s.onerror = () => reject(new Error("AdSense script failed to load"));
    document.head.appendChild(s);
  });
}

export default function AdSlot({
  placement,
  clientId,
  slotId,
  layoutKey,
}: Props) {
  const variant = placement === "search" ? "in-feed" : "sidebar";
  const minHeight = MIN_HEIGHT[placement];
  const insRef = useRef<HTMLModElement>(null);
  const [consentGranted, setConsentGranted] = useState(false);
  const [showHouse, setShowHouse] = useState(
    !clientId || !slotId,
  );
  const pushed = useRef(false);
  const reactId = useId();

  useEffect(() => {
    setConsentGranted(readStoredConsent() === "granted");
    const onGranted = () => setConsentGranted(true);
    window.addEventListener(CONSENT_GRANTED_EVENT, onGranted);
    return () => window.removeEventListener(CONSENT_GRANTED_EVENT, onGranted);
  }, []);

  useEffect(() => {
    if (!clientId || !slotId || !consentGranted) {
      setShowHouse(true);
      return;
    }

    let cancelled = false;
    let observer: MutationObserver | null = null;
    let pollTimer: ReturnType<typeof setInterval> | null = null;

    const markUnfilled = () => {
      if (!cancelled) setShowHouse(true);
    };

    const watchIns = (el: HTMLModElement) => {
      const check = () => {
        const status = el.getAttribute("data-ad-status");
        if (status === "unfilled") markUnfilled();
        else if (status === "filled") setShowHouse(false);
      };
      check();
      observer = new MutationObserver(check);
      observer.observe(el, {
        attributes: true,
        attributeFilter: ["data-ad-status"],
      });
      pollTimer = setInterval(check, 800);
    };

    (async () => {
      try {
        await loadAdSenseScript(clientId);
        if (cancelled || pushed.current || !insRef.current) return;
        pushed.current = true;
        watchIns(insRef.current);
        try {
          (window.adsbygoogle = window.adsbygoogle || []).push({});
        } catch {
          markUnfilled();
        }
      } catch {
        markUnfilled();
      }
    })();

    const failSafe = setTimeout(() => {
      const el = insRef.current;
      if (el && el.getAttribute("data-ad-status") !== "filled") {
        markUnfilled();
      }
    }, 4000);

    return () => {
      cancelled = true;
      observer?.disconnect();
      if (pollTimer) clearInterval(pollTimer);
      clearTimeout(failSafe);
    };
  }, [clientId, slotId, consentGranted]);

  const googleActive = Boolean(
    clientId && slotId && consentGranted && !showHouse,
  );

  return (
    <div className={`ad-slot ad-slot--${variant}`} style={{ minHeight }}>
      <p className="ad-label">{googleActive ? "Advertisement" : "Sponsored"}</p>
      <div className="ad-slot-inner" style={{ minHeight: minHeight - 28 }}>
        {showHouse ? (
          <HouseAd variant={variant} />
        ) : null}
        {clientId && slotId && consentGranted ? (
          <ins
            ref={insRef}
            className="adsbygoogle"
            id={`adsense-${placement}-${reactId.replace(/:/g, "")}`}
            style={{
              display: showHouse ? "none" : "block",
              minHeight: showHouse ? 0 : minHeight - 28,
            }}
            data-ad-client={clientId}
            data-ad-slot={slotId}
            data-ad-format={placement === "search" ? "fluid" : "auto"}
            data-full-width-responsive={
              placement === "search" ? "true" : undefined
            }
            data-ad-layout-key={
              placement === "search" && layoutKey ? layoutKey : undefined
            }
          />
        ) : null}
      </div>
    </div>
  );
}