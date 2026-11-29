import type { Metadata, Viewport } from "next";
import { Inter, JetBrains_Mono } from "next/font/google";
import Header from "@/components/Header";
import { DEFAULT_OG_IMAGE, getSiteUrl, siteRobots } from "@/lib/site";
import "./globals.css";

const inter = Inter({
  subsets: ["latin"],
  variable: "--font-inter",
  display: "swap",
});

const jetbrains = JetBrains_Mono({
  subsets: ["latin"],
  weight: ["400", "500"],
  variable: "--font-jetbrains",
  display: "swap",
});

const siteUrl = getSiteUrl();

export const metadata: Metadata = {
  metadataBase: new URL(siteUrl),
  title: {
    default: "OpenJobs — Find Your Next Role",
    template: "%s — OpenJobs",
  },
  description:
    "OpenJobs — AI-powered job search for Australia. Browse remote, hybrid and on-site roles from top companies.",
  robots: siteRobots(),
  openGraph: {
    type: "website",
    locale: "en_AU",
    url: siteUrl,
    siteName: "OpenJobs",
    images: [{ url: DEFAULT_OG_IMAGE, width: 1200, height: 630, alt: "OpenJobs" }],
  },
  twitter: {
    card: "summary_large_image",
    images: [DEFAULT_OG_IMAGE],
  },
  icons: {
    icon: [{ url: "/icon.svg", type: "image/svg+xml" }],
    shortcut: "/icon.svg",
  },
};

export const viewport: Viewport = {
  themeColor: "#09090f",
};

export default function RootLayout({
  children,
}: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en-AU" className={`${inter.variable} ${jetbrains.variable}`}>
      <body>
        <a href="#main" className="skip-link">
          Skip to main content
        </a>
        <Header />
        <main id="main">{children}</main>
        <footer className="site-footer">
          <div className="foot-logo">
            Open<span>Jobs</span>
          </div>
          © 2026 OpenJobs · AI-powered job search for Australia
        </footer>
      </body>
    </html>
  );
}