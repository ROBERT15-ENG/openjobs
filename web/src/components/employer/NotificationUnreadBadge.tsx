"use client";

import { useEffect, useState } from "react";

export default function NotificationUnreadBadge() {
  const [unread, setUnread] = useState<number | null>(null);

  useEffect(() => {
    let cancelled = false;
    fetch("/api/proxy/notifications/unread-count")
      .then((r) => (r.ok ? r.json() : { unread: 0 }))
      .then((d) => {
        if (!cancelled) setUnread(d.unread ?? 0);
      })
      .catch(() => {
        if (!cancelled) setUnread(0);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  if (!unread) return null;
  return (
    <span className="nav-unread-badge" aria-label={`${unread} unread`}>
      {unread > 99 ? "99+" : unread}
    </span>
  );
}