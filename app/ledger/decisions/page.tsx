import { DecisionReceipt } from "@/components/DecisionReceipt";
import { listDecisions } from "@/lib/content";

export default function DecisionsIndexPage() {
  const decisions = listDecisions()
    .filter((decision) => decision.frontmatter.status !== "reserved")
    .sort(
      (left, right) =>
        right.frontmatter.date.localeCompare(left.frontmatter.date) ||
        right.frontmatter.id.localeCompare(left.frontmatter.id)
    );

  return (
    <div className="page-stack">
      <section className="panel">
        <div className="panel-inner">
          <p className="eyebrow">Decision Receipts</p>
          <h1 className="display-title document-title">Accepted, deferred, rejected, and superseded decisions</h1>
        </div>
      </section>
      <section className="stack-md">
        {decisions.map((decision) => (
          <DecisionReceipt key={decision.frontmatter.id} decision={decision} />
        ))}
      </section>
    </div>
  );
}
