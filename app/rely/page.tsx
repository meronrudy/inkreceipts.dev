import { DocumentCard } from "@/components/DocumentCard";
import { getCollectionIndex, listSpecifications, withoutIndex } from "@/lib/content";
import { renderMdx } from "@/lib/site/mdx";
import { SECTION_INTROS } from "@/lib/site/navigation";

export default async function RelyLandingPage() {
  const indexDocument = getCollectionIndex("specifications");
  const documents = withoutIndex(listSpecifications());
  const body = indexDocument ? await renderMdx(indexDocument.body) : null;

  return (
    <div className="page-stack">
      <section className="panel">
        <div className="panel-inner">
          <p className="eyebrow">{SECTION_INTROS.rely.eyebrow}</p>
          <h1 className="display-title">{SECTION_INTROS.rely.title}</h1>
          <p className="lede">{SECTION_INTROS.rely.description}</p>
          {body}
        </div>
      </section>
      <section className="card-grid card-grid--double">
        {documents.map((document) => (
          <DocumentCard
            key={document.frontmatter.slug}
            href={`/rely/${document.frontmatter.slug}`}
            title={document.frontmatter.title}
            summary={document.frontmatter.summary}
            status={document.frontmatter.status}
            eyebrow="Specification"
          />
        ))}
      </section>
    </div>
  );
}
