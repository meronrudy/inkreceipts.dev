import Link from "next/link";

import type { ParsedDocument } from "@/lib/content";
import type { CapabilityFrontmatter } from "@/lib/content/schema";

type CapabilityHeaderProps = {
  capability: ParsedDocument<CapabilityFrontmatter>;
};

export function CapabilityHeader({ capability }: CapabilityHeaderProps) {
  const { frontmatter } = capability;
  return (
    <section className="panel">
      <div className="panel-inner">
        <p className="eyebrow">{frontmatter.id}</p>
        <h1 className="display-title capability-title">{frontmatter.title}</h1>
        <p className="lede">{frontmatter.summary}</p>
        <dl className="spec-grid">
          <div>
            <dt>Status</dt>
            <dd>{frontmatter.status.toUpperCase()}</dd>
          </div>
          <div>
            <dt>Owner</dt>
            <dd>{frontmatter.owner}</dd>
          </div>
          <div>
            <dt>Target release</dt>
            <dd>v{frontmatter.target_release}</dd>
          </div>
          <div>
            <dt>Trust impact</dt>
            <dd>{frontmatter.trust_impact.toUpperCase()}</dd>
          </div>
          <div>
            <dt>Scope</dt>
            <dd>{frontmatter.scope}</dd>
          </div>
          <div>
            <dt>Updated</dt>
            <dd>{frontmatter.updated}</dd>
          </div>
        </dl>
        <div className="action-row">
          <Link href="/reference/python" className="site-button">
            View contract
          </Link>
          <a href="#evidence" className="site-button site-button--ghost">
            View evidence
          </a>
          <a href="#decisions" className="site-button site-button--ghost">
            View decisions
          </a>
          <a href="#implementation" className="site-button site-button--ghost">
            View implementation
          </a>
        </div>
      </div>
    </section>
  );
}
