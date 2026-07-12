import { notFound } from "next/navigation";

import { getSecurityPage, listSecurityPages, withoutIndex } from "@/lib/content";
import { renderMdx } from "@/lib/site/mdx";

export function generateStaticParams() {
  return withoutIndex(listSecurityPages()).map((document) => ({ slug: document.frontmatter.slug }));
}

export default async function SecurityPage({ params }: { params: Promise<{ slug: string }> }) {
  const { slug } = await params;
  const document = getSecurityPage(slug);
  if (!document) {
    notFound();
  }

  const body = await renderMdx(document.body);

  return (
    <div className="page-stack">
      <section className="panel">
        <div className="panel-inner">
          <p className="eyebrow">Security</p>
          <h1 className="display-title document-title">{document.frontmatter.title}</h1>
          <p className="lede">{document.frontmatter.summary}</p>
          <div className="spec-grid">
            <div>
              <dt>Status</dt>
              <dd>{document.frontmatter.status.toUpperCase()}</dd>
            </div>
            <div>
              <dt>Scope</dt>
              <dd>{document.frontmatter.security_scope}</dd>
            </div>
            <div>
              <dt>Updated</dt>
              <dd>{document.frontmatter.updated}</dd>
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
