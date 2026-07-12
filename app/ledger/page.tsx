import { BuildNext } from "@/components/BuildNext";
import { DecisionReceipt } from "@/components/DecisionReceipt";
import { DocumentCard } from "@/components/DocumentCard";
import { OpenQuestion } from "@/components/OpenQuestion";
import {
  listCapabilities,
  listDecisions,
  listProducts,
  listQuestions
} from "@/lib/content";
import { getBuildNext } from "@/lib/site/generated";

const STATUS_COLUMNS = [
  "observed",
  "proposed",
  "specifying",
  "approved",
  "ready",
  "building",
  "proving",
  "verified",
  "released"
] as const;

export default function LedgerPage() {
  const capabilities = listCapabilities();
  const buildNext = getBuildNext();
  const questions = listQuestions().filter((question) => question.frontmatter.status !== "resolved");
  const decisions = listDecisions()
    .filter((decision) => decision.frontmatter.status !== "reserved")
    .sort(
      (left, right) =>
        right.frontmatter.date.localeCompare(left.frontmatter.date) ||
        right.frontmatter.id.localeCompare(left.frontmatter.id)
    )
    .slice(0, 4);
  const products = listProducts();

  return (
    <div className="page-stack">
      <section className="panel">
        <div className="panel-inner">
          <p className="eyebrow">Build Ledger</p>
          <h1 className="display-title document-title">The governed build sequence</h1>
          <p className="lede">
            Refactor the existing prototype into a narrow underwriting SDK, prove five consequential receipt patterns,
            establish defensible signature and trust semantics, publish a verifiable format, and place the SDK into
            real underwriting codebases.
          </p>
        </div>
      </section>

      <section className="panel">
        <div className="panel-inner">
          <p className="eyebrow">Status Columns</p>
          <div className="status-board">
            {STATUS_COLUMNS.map((status) => (
              <section key={status} className="status-column">
                <h2>{status.toUpperCase()}</h2>
                <div className="stack-sm">
                  {capabilities
                    .filter((capability) => capability.frontmatter.status === status)
                    .map((capability) => (
                      <DocumentCard
                        key={capability.frontmatter.id}
                        href={`/ledger/capabilities/${capability.frontmatter.id}`}
                        title={capability.frontmatter.title}
                        summary={capability.frontmatter.summary}
                        eyebrow={capability.frontmatter.id}
                      />
                    ))}
                </div>
              </section>
            ))}
          </div>
        </div>
      </section>

      <div className="two-column">
        <section className="panel">
          <div className="panel-inner">
            <p className="eyebrow">Build Next</p>
            <BuildNext entries={buildNext} />
          </div>
        </section>
        <section className="panel">
          <div className="panel-inner">
            <p className="eyebrow">Blocking Questions</p>
            <div className="stack-md">
              {questions.map((question) => (
                <OpenQuestion key={question.frontmatter.id} question={question} />
              ))}
            </div>
          </div>
        </section>
      </div>

      <div className="two-column">
        <section className="panel">
          <div className="panel-inner">
            <p className="eyebrow">Recent Decisions</p>
            <div className="stack-md">
              {decisions.map((decision) => (
                <DecisionReceipt key={decision.frontmatter.id} decision={decision} />
              ))}
            </div>
          </div>
        </section>
        <section className="panel">
          <div className="panel-inner">
            <p className="eyebrow">Deferred Product Lines</p>
            <div className="stack-md">
              {products.map((product) => (
                <DocumentCard
                  key={product.frontmatter.id}
                  href="/ledger/deferred-products"
                  title={product.frontmatter.title}
                  summary={product.frontmatter.summary}
                  status="deferred"
                  eyebrow={product.frontmatter.id}
                />
              ))}
            </div>
          </div>
        </section>
      </div>
    </div>
  );
}
