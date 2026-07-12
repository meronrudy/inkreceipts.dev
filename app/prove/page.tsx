import { DocumentCard } from "@/components/DocumentCard";
import { getCollectionIndex, listProveGuides, withoutIndex } from "@/lib/content";
import { renderMdx } from "@/lib/site/mdx";
import { SECTION_INTROS } from "@/lib/site/navigation";

export default async function ProveLandingPage() {
  const indexDocument = getCollectionIndex("prove");
  const guides = withoutIndex(listProveGuides());
  const body = indexDocument ? await renderMdx(indexDocument.body) : null;

  return (
    <div className="page-stack">
      <section className="panel">
        <div className="panel-inner">
          <p className="eyebrow">{SECTION_INTROS.prove.eyebrow}</p>
          <h1 className="display-title">{SECTION_INTROS.prove.title}</h1>
          <p className="lede">{SECTION_INTROS.prove.description}</p>
          {body}
        </div>
      </section>
      <section className="card-grid card-grid--double">
        {guides.map((guide) => (
          <DocumentCard
            key={guide.frontmatter.slug}
            href={`/prove/${guide.frontmatter.slug}`}
            title={guide.frontmatter.title}
            summary={guide.frontmatter.summary}
            status={guide.frontmatter.status}
            eyebrow="Guide"
          />
        ))}
      </section>
    </div>
  );
}
