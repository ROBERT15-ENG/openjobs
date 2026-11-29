import type { Metadata } from "next";
import Link from "next/link";
import { absoluteUrl, siteRobots } from "@/lib/site";

export const metadata: Metadata = {
  title: "Page not found",
  description: "The page you requested is not available on OpenJobs.",
  alternates: { canonical: absoluteUrl("/404") },
  robots: siteRobots(),
};

export default function NotFound() {
  return (
    <div className="empty-state">
      <h1>Page not found</h1>
      <p>The page you’re looking for doesn’t exist or has expired.</p>
      <p style={{ marginTop: "1.5rem" }}>
        <Link className="btn btn-primary" href="/">
          Browse jobs
        </Link>
      </p>
    </div>
  );
}