import Link from "next/link";

import type { ParsedDocument } from "@/lib/content";
import type { DecisionFrontmatter } from "@/lib/content/schema";

type DecisionReceiptProps = {
  decision: ParsedDocument<DecisionFrontmatter>;
};

export function DecisionReceipt({ decision }: DecisionReceiptProps) {
  return (
    <article className="record-card">
      <div className="record-card__header">
        <p className="record-card__id">{decision.frontmatter.id}</p>
        <span className={`status-badge status-badge--${decision.frontmatter.status}`}>{decision.frontmatter.status.toUpperCase()}</span>
      </div>
      <h3 className="record-card__title">
        <Link href={`/ledger/decisions/${decision.frontmatter.id}`}>{decision.frontmatter.title}</Link>
      </h3>
      <p className="lede compact">{decision.frontmatter.summary}</p>
      <p className="record-card__meta">Date: {decision.frontmatter.date}</p>
    </article>
  );
}
