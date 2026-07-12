import type { Metadata } from "next";
import { Fraunces, IBM_Plex_Mono, IBM_Plex_Sans } from "next/font/google";
import type { ReactNode } from "react";

import { SiteFooter } from "@/components/SiteFooter";
import { SiteHeader } from "@/components/SiteHeader";
import { getSiteState } from "@/lib/site/generated";

import "./globals.css";

const displayFont = Fraunces({
  subsets: ["latin"],
  variable: "--font-display"
});

const bodyFont = IBM_Plex_Sans({
  subsets: ["latin"],
  weight: ["400", "500", "600"],
  variable: "--font-body"
});

const monoFont = IBM_Plex_Mono({
  subsets: ["latin"],
  weight: ["400", "500"],
  variable: "--font-mono"
});

export const metadata: Metadata = {
  title: "Ink Receipts Docs",
  description:
    "The public proof ledger for Ink Receipts—where developers learn the protocol, the project records what it intends to build, and capabilities advance only when their evidence is complete."
};

export default function RootLayout({
  children
}: Readonly<{
  children: ReactNode;
}>) {
  const siteState = getSiteState();

  return (
    <html lang="en">
      <body className={`${displayFont.variable} ${bodyFont.variable} ${monoFont.variable}`}>
        <div className="site-frame">
          <div className="ambient ambient--one" />
          <div className="ambient ambient--two" />
          <SiteHeader currentSdk={siteState.current_sdk} documentationStatus={siteState.documentation_status} />
          <main className="site-main">{children}</main>
          <SiteFooter
            repositoryCommit={siteState.repository_commit}
            sdkVersion={siteState.current_sdk}
            schemaVersion={siteState.schema_version}
            lastSiteVerification={siteState.last_site_verification}
          />
        </div>
      </body>
    </html>
  );
}
