import { DocumentCard } from "@/components/DocumentCard";
import { getCollectionIndex, listSecurityPages, withoutIndex } from "@/lib/content";
import { renderMdx } from "@/lib/site/mdx";
import { SECTION_INTROS } from "@/lib/site/navigation";

export default async function SecurityLandingPage() {
  const indexDocument = getCollectionIndex("security");
  const documents = withoutIndex(listSecurityPages());
  const body = indexDocument ? await renderMdx(indexDocument.body) : null;

  return (
    <div className="page-stack">
      <section className="panel">
        <div className="panel-inner">
          <p className="eyebrow">{SECTION_INTROS.security.eyebrow}</p>
          <h1 className="display-title">{SECTION_INTROS.security.title}</h1>
          <p className="lede">{SECTION_INTROS.security.description}</p>
          {body}
        </div>
      </section>
      <section className="card-grid card-grid--double">
        {documents.map((document) => (
          <DocumentCard
            key={document.frontmatter.slug}
            href={`/security/${document.frontmatter.slug}`}
            title={document.frontmatter.title}
            summary={document.frontmatter.summary}
            status={document.frontmatter.status}
            eyebrow="Security"
          />
        ))}
      </section>
    </div>
  );
}
