import { redirect } from "next/navigation";
import Link from "next/link";
import { buildProContext } from "@/lib/pro";
import { getSessionUser } from "@/lib/session";
import ProSubscribeButton from "@/components/ProSubscribeButton";
import ProTrialButton from "@/components/ProTrialButton";

export default async function AccountPage() {
  const user = await getSessionUser();
  if (!user) redirect("/login");
  if (user.role === "employer") redirect("/employer/settings");
  const pro = await buildProContext(user);

  return (
    <article className="account-page">
      <h1>Account</h1>
      <p className="user-chip">{user.email}</p>

      <section className="account-card">
        <h2>OpenJobs Pro</h2>
        {pro.pro_access ? (
          <p>
            You have Pro access
            {pro.pro_days_left != null && pro.pro_days_left > 0
              ? ` — trial ends in ${pro.pro_days_left} day(s)`
              : ""}
            .
          </p>
        ) : (
          <p>Visa sponsorship filter, likelihood badges, and sponsorship alerts are locked.</p>
        )}
        <p className="muted">Status: {pro.pro_status ?? "none"}</p>
        {!pro.launch_free && (
          <>
            <ProTrialButton
              loggedIn
              trialUsed={Boolean(user.pro_trial_used)}
              label={
                user.pro_trial_used
                  ? "Trial used — see Pro plans"
                  : "Start free 14-day trial"
              }
            />
            {pro.payments_mode === "live" && (
              <ProSubscribeButton hasPro={pro.pro_access} />
            )}
          </>
        )}
        <p>
          <Link href="/pro">View Pro plans →</Link>
        </p>
      </section>
    </article>
  );
}