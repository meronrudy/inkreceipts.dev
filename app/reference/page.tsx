import { DocumentCard } from "@/components/DocumentCard";
import { getCollectionIndex, listReferencePages, withoutIndex } from "@/lib/content";
import { renderMdx } from "@/lib/site/mdx";
import { SECTION_INTROS } from "@/lib/site/navigation";

export default async function ReferenceLandingPage() {
  const indexDocument = getCollectionIndex("reference");
  const documents = withoutIndex(listReferencePages());
  const body = indexDocument ? await renderMdx(indexDocument.body) : null;

  return (
    <div className="page-stack">
      <section className="panel">
        <div className="panel-inner">
          <p className="eyebrow">{SECTION_INTROS.reference.eyebrow}</p>
          <h1 className="display-title">{SECTION_INTROS.reference.title}</h1>
          <p className="lede">{SECTION_INTROS.reference.description}</p>
          {body}
        </div>
      </section>
      <section className="card-grid card-grid--double">
        {documents.map((document) => (
          <DocumentCard
            key={document.frontmatter.slug}
            href={`/reference/${document.frontmatter.slug}`}
            title={document.frontmatter.title}
            summary={document.frontmatter.summary}
            status={document.frontmatter.status}
            eyebrow="Reference"
          />
        ))}
      </section>
    </div>
  );
}
