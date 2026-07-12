import { DocumentCard } from "@/components/DocumentCard";
import { listCapabilities } from "@/lib/content";

export default function CapabilitiesIndexPage() {
  const capabilities = listCapabilities();

  return (
    <div className="page-stack">
      <section className="panel">
        <div className="panel-inner">
          <p className="eyebrow">Capabilities</p>
          <h1 className="display-title document-title">Canonical capability records</h1>
          <p className="lede">Every capability page defines the public contract, non-goals, dependencies, and exit evidence for one bounded unit of work.</p>
        </div>
      </section>
      <section className="card-grid card-grid--double">
        {capabilities.map((capability) => (
          <DocumentCard
            key={capability.frontmatter.id}
            href={`/ledger/capabilities/${capability.frontmatter.id}`}
            title={capability.frontmatter.title}
            summary={capability.frontmatter.summary}
            status={capability.frontmatter.status}
            eyebrow={capability.frontmatter.id}
          />
        ))}
      </section>
    </div>
  );
}
