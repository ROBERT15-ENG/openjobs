import Link from "next/link";
import type { ReactNode } from "react";

type Props = {
  title: string;
  version: string;
  children: ReactNode;
};

export default function LegalShell({ title, version, children }: Props) {
  return (
    <article className="legal-page">
      <nav className="legal-page-nav" aria-label="Legal">
        <Link href="/">Home</Link>
        <Link href="/privacy">Privacy</Link>
        <Link href="/terms">Terms</Link>
        <Link href="/cookies">Cookies</Link>
      </nav>
      <h1>{title}</h1>
      <p className="legal-draft-banner" role="note">
        <strong>Draft — not legal advice.</strong> This text must be reviewed by
        qualified counsel in Australia and Kenya before production launch.
      </p>
      <p className="legal-version">Version {version} · Australia &amp; Kenya</p>
      <div className="legal-prose">{children}</div>
    </article>
  );
}