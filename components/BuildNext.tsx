import Link from "next/link";

import type { BuildNextEntry } from "@/lib/site/generated";

type BuildNextProps = {
  entries: BuildNextEntry[];
  compact?: boolean;
};

export function BuildNext({ entries, compact = false }: BuildNextProps) {
  const visibleEntries = compact ? entries.slice(0, 3) : entries;

  return (
    <div className="stack-md">
      {visibleEntries.map((entry) => (
        <article key={entry.capability} className="record-card">
          <div className="record-card__header">
            <p className="record-card__id">{entry.capability}</p>
            <span className={`status-badge status-badge--${entry.status.toLowerCase()}`}>{entry.status}</span>
          </div>
          <h3 className="record-card__title">
            <Link href={entry.href}>{entry.title}</Link>
          </h3>
          <dl className="record-card__grid">
            <div>
              <dt>Why next</dt>
              <dd>{entry.reason}</dd>
            </div>
            <div>
              <dt>Dependencies</dt>
              <dd>{entry.dependencies.length > 0 ? entry.dependencies.join(", ") : "None"}</dd>
            </div>
            <div>
              <dt>Evidence gap</dt>
              <dd>{entry.evidence_gap}</dd>
            </div>
            <div>
              <dt>Unblocks</dt>
              <dd>{entry.unblocks.length > 0 ? entry.unblocks.join(", ") : "No direct downstream capabilities"}</dd>
            </div>
          </dl>
        </article>
      ))}
    </div>
  );
}
