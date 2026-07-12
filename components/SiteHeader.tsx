import Link from "next/link";

import { PRIMARY_NAV, GITHUB_URL } from "@/lib/site/navigation";

type SiteHeaderProps = {
  currentSdk: string;
  documentationStatus: string;
};

export function SiteHeader({ currentSdk, documentationStatus }: SiteHeaderProps) {
  return (
    <header className="site-header">
      <div className="site-header__topline">
        <Link href="/" className="site-brand">
          <span className="site-brand__mark">Ink Receipts</span>
          <span className="site-brand__sub">The Proof Ledger</span>
        </Link>
        <div className="site-status-pillset">
          <span className="site-pill">Current SDK: {currentSdk}</span>
          <span className="site-pill">Documentation status: {documentationStatus}</span>
        </div>
      </div>
      <div className="site-header__nav">
        <nav className="site-nav" aria-label="Primary">
          {PRIMARY_NAV.map((item) => (
            <Link key={item.href} href={item.href} className="site-nav__link">
              {item.title}
            </Link>
          ))}
        </nav>
        <div className="site-header__actions">
          <a href={GITHUB_URL} className="site-utility-link">
            GitHub
          </a>
          <Link href="/prove/install" className="site-button site-button--ghost">
            Install
          </Link>
        </div>
      </div>
    </header>
  );
}
