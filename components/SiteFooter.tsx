type SiteFooterProps = {
  repositoryCommit: string;
  sdkVersion: string;
  schemaVersion: string;
  lastSiteVerification: string;
};

export function SiteFooter({
  repositoryCommit,
  sdkVersion,
  schemaVersion,
  lastSiteVerification
}: SiteFooterProps) {
  return (
    <footer className="site-footer">
      <div>
        <p className="site-footer__brand">Ink Receipts</p>
        <p className="site-footer__tagline">Evidence for consequential underwriting actions.</p>
      </div>
      <dl className="site-footer__grid">
        <div>
          <dt>Documentation status</dt>
          <dd>Experimental</dd>
        </div>
        <div>
          <dt>Repository commit</dt>
          <dd>{repositoryCommit}</dd>
        </div>
        <div>
          <dt>SDK version</dt>
          <dd>{sdkVersion}</dd>
        </div>
        <div>
          <dt>Schema version</dt>
          <dd>{schemaVersion}</dd>
        </div>
        <div>
          <dt>Last site verification</dt>
          <dd>{lastSiteVerification}</dd>
        </div>
        <div>
          <dt>Security</dt>
          <dd>/rely/privacy</dd>
        </div>
        <div>
          <dt>Compatibility</dt>
          <dd>/rely/compatibility</dd>
        </div>
        <div>
          <dt>GitHub</dt>
          <dd>meronrudy/inkreceipts.dev</dd>
        </div>
      </dl>
    </footer>
  );
}
