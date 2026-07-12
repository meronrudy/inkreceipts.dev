import { notFound } from "next/navigation";

import { getSpecification, listSpecifications, withoutIndex } from "@/lib/content";
import { renderMdx } from "@/lib/site/mdx";

export function generateStaticParams() {
  return withoutIndex(listSpecifications()).map((document) => ({ slug: document.frontmatter.slug }));
}

export default async function SpecificationPage({ params }: { params: Promise<{ slug: string }> }) {
  const { slug } = await params;
  const specification = getSpecification(slug);
  if (!specification) {
    notFound();
  }

  const body = await renderMdx(specification.body);

  return (
    <div className="page-stack">
      <section className="panel">
        <div className="panel-inner">
          <p className="eyebrow">Rely on It</p>
          <h1 className="display-title document-title">{specification.frontmatter.title}</h1>
          <p className="lede">{specification.frontmatter.summary}</p>
          <div className="spec-grid">
            <div>
              <dt>Status</dt>
              <dd>{specification.frontmatter.status.toUpperCase()}</dd>
            </div>
            <div>
              <dt>Normative scope</dt>
              <dd>{specification.frontmatter.normative_scope}</dd>
            </div>
            <div>
              <dt>Updated</dt>
              <dd>{specification.frontmatter.updated}</dd>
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
