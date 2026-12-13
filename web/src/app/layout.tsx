import type { Metadata, Viewport } from "next";
import { Inter, JetBrains_Mono } from "next/font/google";
import Header from "@/components/Header";
import { enableInAppApply } from "@/lib/feature-flags";
import {
  rootMetadataDescription,
  rootMetadataTitle,
  V1_FOOTER_TAG,
} from "@/lib/marketing-copy";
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

const siteUrl =
  process.env.NEXT_PUBLIC_SITE_URL?.replace(/\/$/, "") ??
  "https://openjobs.com.au";

const ogTitle = rootMetadataTitle();
const ogDescription = rootMetadataDescription();

export const metadata: Metadata = {
  metadataBase: new URL(siteUrl),
  title: {
    default: ogTitle,
    template: "%s — OpenJobs",
  },
  description: ogDescription,
  openGraph: {
    title: ogTitle,
    description: ogDescription,
    images: [
      {
        url: "/og-image.png",
        width: 1200,
        height: 630,
        alt: "Openjobs — Australian Visa Sponsorship Jobs",
      },
    ],
  },
  twitter: {
    card: "summary_large_image",
    title: ogTitle,
    description: ogDescription,
    images: ["/og-image.png"],
  },
};

export const viewport: Viewport = {
  themeColor: "#09090f",
};

export default function RootLayout({
  children,
}: Readonly<{ children: React.ReactNode }>) {
  const footerTag = enableInAppApply()
    ? "AI-powered job search for Australia"
    : V1_FOOTER_TAG;

  return (
    <html lang="en" className={`${inter.variable} ${jetbrains.variable}`}>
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
          © 2026 OpenJobs · {footerTag}
        </footer>
      </body>
    </html>
  );
}