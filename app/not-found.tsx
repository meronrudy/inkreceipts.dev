import Link from "next/link";

export default function NotFound() {
  return (
    <section className="panel">
      <div className="panel-inner">
        <p className="eyebrow">Not Found</p>
        <h1 className="display-title document-title">This ledger record does not exist.</h1>
        <p className="lede">The requested route is not part of the current proof ledger build.</p>
        <Link href="/" className="site-button">
          Return home
        </Link>
      </div>
    </section>
  );
}
