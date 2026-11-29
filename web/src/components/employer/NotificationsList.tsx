"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import type { AppNotification } from "@/lib/types";
import { timeAgo } from "@/lib/format";

export default function NotificationsList({
  initial,
}: {
  initial: AppNotification[];
}) {
  const router = useRouter();
  const [items, setItems] = useState(initial);
  const [busy, setBusy] = useState(false);

  async function markRead(id: number) {
    setItems((cur) =>
      cur.map((n) =>
        n.id === id ? { ...n, read_at: new Date().toISOString() } : n,
      ),
    );
    await fetch(`/api/proxy/notifications/${id}/read`, { method: "PATCH" });
    router.refresh();
  }

  async function markAll() {
    setBusy(true);
    try {
      await fetch("/api/proxy/notifications/read-all", { method: "POST" });
      setItems((cur) =>
        cur.map((n) => ({
          ...n,
          read_at: n.read_at ?? new Date().toISOString(),
        })),
      );
      router.refresh();
    } finally {
      setBusy(false);
    }
  }

  if (!items.length) {
    return (
      <div className="empty-state">
        <div className="emoji">🔔</div>
        <h3>No notifications</h3>
        <p>When someone applies to your on-site listings, you will see an alert here.</p>
      </div>
    );
  }

  return (
    <>
      <div className="card-header" style={{ marginBottom: "1rem" }}>
        <div className="card-title">Your notifications</div>
        <button
          type="button"
          className="btn btn-ghost"
          disabled={busy}
          onClick={() => markAll()}
        >
          Mark all read
        </button>
      </div>
      <ul className="notification-list">
        {items.map((n) => (
          <li
            key={n.id}
            className={`notification-item${n.read_at ? "" : " unread"}`}
          >
            <div className="notification-body">
              <strong>{n.title}</strong>
              {n.body ? <p>{n.body}</p> : null}
              <span className="notification-time">{timeAgo(n.created_at)}</span>
            </div>
            <div className="notification-actions">
              {n.link_url ? (
                <Link className="btn btn-primary btn-sm" href={n.link_url}>
                  View application
                </Link>
              ) : null}
              {!n.read_at ? (
                <button
                  type="button"
                  className="btn btn-ghost btn-sm"
                  onClick={() => markRead(n.id)}
                >
                  Mark read
                </button>
              ) : null}
            </div>
          </li>
        ))}
      </ul>
    </>
  );
}