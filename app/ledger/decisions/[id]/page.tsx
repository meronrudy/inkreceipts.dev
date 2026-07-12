import { notFound } from "next/navigation";

import { getDecision, listDecisions } from "@/lib/content";
import { renderMdx } from "@/lib/site/mdx";

export function generateStaticParams() {
  return listDecisions().map((decision) => ({ id: decision.frontmatter.id }));
}

export default async function DecisionDetailPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const decision = getDecision(id);
  if (!decision) {
    notFound();
  }

  const body = await renderMdx(decision.body);

  return (
    <div className="page-stack">
      <section className="panel">
        <div className="panel-inner">
          <p className="eyebrow">{decision.frontmatter.id}</p>
          <h1 className="display-title document-title">{decision.frontmatter.title}</h1>
          <p className="lede">{decision.frontmatter.summary}</p>
          <div className="spec-grid">
            <div>
              <dt>Status</dt>
              <dd>{decision.frontmatter.status.toUpperCase()}</dd>
            </div>
            <div>
              <dt>Date</dt>
              <dd>{decision.frontmatter.date}</dd>
            </div>
            <div>
              <dt>Owners</dt>
              <dd>{decision.frontmatter.owners.join(", ")}</dd>
            </div>
          </div>
        </div>
      </section>
      <section className="panel">
        <div className="panel-inner prose-shell">{body}</div>
      </section>
    </div>
  );
}
