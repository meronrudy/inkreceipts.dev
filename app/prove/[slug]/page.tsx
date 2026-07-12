import { notFound } from "next/navigation";

import { ClaimBoundary } from "@/components/ClaimBoundary";
import { getProveGuide, listProveGuides, withoutIndex } from "@/lib/content";
import { renderMdx } from "@/lib/site/mdx";

export function generateStaticParams() {
  return withoutIndex(listProveGuides()).map((guide) => ({ slug: guide.frontmatter.slug }));
}

export default async function ProveGuidePage({ params }: { params: Promise<{ slug: string }> }) {
  const { slug } = await params;
  const guide = getProveGuide(slug);
  if (!guide) {
    notFound();
  }

  const body = await renderMdx(guide.body);

  return (
    <div className="page-stack">
      <section className="panel">
        <div className="panel-inner">
          <p className="eyebrow">Prove It</p>
          <h1 className="display-title document-title">{guide.frontmatter.title}</h1>
          <p className="lede">{guide.frontmatter.summary}</p>
          <div className="spec-grid">
            <div>
              <dt>Status</dt>
              <dd>{guide.frontmatter.status.toUpperCase()}</dd>
            </div>
            <div>
              <dt>Owner</dt>
              <dd>{guide.frontmatter.owner}</dd>
            </div>
            <div>
              <dt>Updated</dt>
              <dd>{guide.frontmatter.updated}</dd>
            </div>
          </div>
        </div>
      </section>
      <section className="panel">
        <div className="panel-inner prose-shell">{body}</div>
      </section>
      {guide.frontmatter.claim_boundary ? (
        <ClaimBoundary
          proves={guide.frontmatter.claim_boundary.proves}
          doesNotProve={guide.frontmatter.claim_boundary.does_not_prove}
        />
      ) : null}
    </div>
  );
}
