import Link from "next/link";

type DocumentCardProps = {
  href: string;
  title: string;
  summary: string;
  status?: string;
  eyebrow?: string;
};

export function DocumentCard({ href, title, summary, status, eyebrow }: DocumentCardProps) {
  return (
    <article className="record-card">
      <div className="record-card__header">
        <p className="record-card__id">{eyebrow ?? "Document"}</p>
        {status ? <span className={`status-badge status-badge--${status.toLowerCase()}`}>{status.toUpperCase()}</span> : null}
      </div>
      <h3 className="record-card__title">
        <Link href={href}>{title}</Link>
      </h3>
      <p className="lede compact">{summary}</p>
    </article>
  );
}
