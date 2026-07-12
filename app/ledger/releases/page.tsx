import { DocumentCard } from "@/components/DocumentCard";
import { listReleases } from "@/lib/content";

export default function ReleasesPage() {
  const releases = listReleases();

  return (
    <div className="page-stack">
      <section className="panel">
        <div className="panel-inner">
          <p className="eyebrow">Releases</p>
          <h1 className="display-title document-title">Published and planned release records</h1>
        </div>
      </section>
      <section className="card-grid card-grid--double">
        {releases.map((release) => (
          <DocumentCard
            key={release.frontmatter.id}
            href="/reference/versions"
            title={release.frontmatter.title}
            summary={release.frontmatter.summary}
            status={release.frontmatter.status}
            eyebrow={release.frontmatter.id}
          />
        ))}
      </section>
    </div>
  );
}
