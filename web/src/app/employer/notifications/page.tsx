import type { Metadata } from "next";
import NotificationsList from "@/components/employer/NotificationsList";
import { getEmployerNotifications } from "@/lib/employer-api";
import { getToken } from "@/lib/session";

export const metadata: Metadata = { title: "Notifications" };

export default async function EmployerNotificationsPage() {
  const token = await getToken();
  const items = await getEmployerNotifications(token!);

  return (
    <>
      <h1 className="page-title">Notifications</h1>
      <p className="page-sub">New applications to your OpenJobs listings.</p>
      <div className="card">
        <NotificationsList initial={items} />
      </div>
    </>
  );
}