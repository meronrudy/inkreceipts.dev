import { notFound } from "next/navigation";

import { CapabilityHeader } from "@/components/CapabilityHeader";
import { ClaimBoundary } from "@/components/ClaimBoundary";
import { DecisionReceipt } from "@/components/DecisionReceipt";
import { EvidenceRail } from "@/components/EvidenceRail";
import { OpenQuestion } from "@/components/OpenQuestion";
import { ReleaseGate } from "@/components/ReleaseGate";
import { getCapability, getDecision, getQuestion, listCapabilities } from "@/lib/content";
import { getEvidenceRegistry } from "@/lib/site/generated";
import { renderMdx } from "@/lib/site/mdx";

export function generateStaticParams() {
  return listCapabilities().map((capability) => ({ id: capability.frontmatter.id }));
}

export default async function CapabilityDetailPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const capability = getCapability(id);
  if (!capability) {
    notFound();
  }

  const decisions = capability.frontmatter.evidence.decisions
    .map((decisionId) => getDecision(decisionId))
    .filter((decision): decision is NonNullable<typeof decision> => Boolean(decision));
  const questions = capability.frontmatter.open_questions
    .map((questionId) => getQuestion(questionId))
    .filter((question): question is NonNullable<typeof question> => Boolean(question));
  const body = await renderMdx(capability.body);
  const evidenceItems = getEvidenceRegistry().capabilities[capability.frontmatter.id] ?? [];

  return (
    <div className="page-stack">
      <CapabilityHeader capability={capability} />
      <div className="three-column">
        <div className="three-column__main">
          <section className="panel">
            <div className="panel-inner">
              <p className="eyebrow">Capability statement</p>
              <h2 className="section-title">{capability.frontmatter.capability_statement}</h2>
              <div className="prose-shell">{body}</div>
            </div>
          </section>

          <section className="panel">
            <div className="panel-inner">
              <p className="eyebrow">What Changes</p>
              <div className="two-column">
                <div>
                  <h3 className="content-h3">Added</h3>
                  <ul className="content-list">
                    {capability.frontmatter.public_behavior.added.map((item) => (
                      <li key={item}>{item}</li>
                    ))}
                  </ul>
                </div>
                <div>
                  <h3 className="content-h3">Changed</h3>
                  <ul className="content-list">
                    {capability.frontmatter.public_behavior.changed.map((item) => (
                      <li key={item}>{item}</li>
                    ))}
                  </ul>
                  <h3 className="content-h3">Removed</h3>
                  <ul className="content-list">
                    {capability.frontmatter.public_behavior.removed.map((item) => (
                      <li key={item}>{item}</li>
                    ))}
                  </ul>
                </div>
              </div>
            </div>
          </section>

          <section className="panel">
            <div className="panel-inner">
              <p className="eyebrow">Public Contract</p>
              <div className="table-shell">
                <table className="data-table">
                  <tbody>
                    <tr>
                      <th>Python API</th>
                      <td>{capability.frontmatter.public_contract.python_api.join("; ")}</td>
                    </tr>
                    <tr>
                      <th>CLI behavior</th>
                      <td>{capability.frontmatter.public_contract.cli_behavior.join("; ")}</td>
                    </tr>
                    <tr>
                      <th>Data model</th>
                      <td>{capability.frontmatter.public_contract.data_model.join("; ")}</td>
                    </tr>
                    <tr>
                      <th>Schema</th>
                      <td>{capability.frontmatter.public_contract.schema.join("; ") || "No standalone schema change."}</td>
                    </tr>
                    <tr>
                      <th>Error findings</th>
                      <td>{capability.frontmatter.public_contract.errors.join("; ")}</td>
                    </tr>
                    <tr>
                      <th>Version impact</th>
                      <td>{capability.frontmatter.public_contract.version_impact}</td>
                    </tr>
                  </tbody>
                </table>
              </div>
            </div>
          </section>

          <ClaimBoundary
            proves={capability.frontmatter.claim_boundary.proves}
            doesNotProve={capability.frontmatter.claim_boundary.does_not_prove}
          />

          <section className="panel">
            <div className="panel-inner">
              <p className="eyebrow">Failure Model</p>
              <div className="table-shell">
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>Code</th>
                      <th>Condition</th>
                      <th>Meaning</th>
                    </tr>
                  </thead>
                  <tbody>
                    {capability.frontmatter.failure_model.map((item) => (
                      <tr key={item.code}>
                        <td>{item.code}</td>
                        <td>{item.condition}</td>
                        <td>{item.meaning}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </section>

          <section className="panel">
            <div className="panel-inner">
              <p className="eyebrow">Dependencies</p>
              <div className="two-column">
                <div>
                  <h3 className="content-h3">Requires</h3>
                  <ul className="content-list">
                    {capability.frontmatter.dependencies.requires.map((dependency) => (
                      <li key={dependency}>{dependency}</li>
                    ))}
                  </ul>
                </div>
                <div>
                  <h3 className="content-h3">Blocks</h3>
                  <ul className="content-list">
                    {capability.frontmatter.dependencies.blocks.map((dependency) => (
                      <li key={dependency}>{dependency}</li>
                    ))}
                  </ul>
                </div>
              </div>
            </div>
          </section>

          <section className="panel">
            <div className="panel-inner" id="implementation">
              <p className="eyebrow">Scope Estimate — Not An Exit Criterion</p>
              <div className="spec-grid">
                <div>
                  <dt>Executable implementation</dt>
                  <dd>
                    {capability.frontmatter.implementation.executable_loc.low}–{capability.frontmatter.implementation.executable_loc.high} LOC
                  </dd>
                </div>
                <div>
                  <dt>Test implementation</dt>
                  <dd>
                    {capability.frontmatter.implementation.test_loc.low}–{capability.frontmatter.implementation.test_loc.high} LOC
                  </dd>
                </div>
                <div>
                  <dt>Fixtures</dt>
                  <dd>
                    {capability.frontmatter.implementation.fixture_count.low}–{capability.frontmatter.implementation.fixture_count.high}
                  </dd>
                </div>
                <div>
                  <dt>Published vectors</dt>
                  <dd>
                    {capability.frontmatter.implementation.vector_count.low}–{capability.frontmatter.implementation.vector_count.high}
                  </dd>
                </div>
                <div>
                  <dt>Specification sections</dt>
                  <dd>{capability.frontmatter.implementation.specification_sections}</dd>
                </div>
                <div>
                  <dt>Independent implementations required</dt>
                  <dd>{capability.frontmatter.implementation.independent_implementations_required ? "Yes" : "No"}</dd>
                </div>
              </div>
            </div>
          </section>

          <section className="panel">
            <div className="panel-inner">
              <p className="eyebrow">Exit Evidence</p>
              <ReleaseGate items={capability.frontmatter.release_gate} />
            </div>
          </section>

          <section className="panel" id="decisions">
            <div className="panel-inner">
              <p className="eyebrow">Decision History</p>
              <div className="stack-md">
                {decisions.map((decision) => (
                  <DecisionReceipt key={decision.frontmatter.id} decision={decision} />
                ))}
              </div>
            </div>
          </section>

          {questions.length > 0 ? (
            <section className="panel">
              <div className="panel-inner">
                <p className="eyebrow">Open Questions</p>
                <div className="stack-md">
                  {questions.map((question) => (
                    <OpenQuestion key={question.frontmatter.id} question={question} />
                  ))}
                </div>
              </div>
            </section>
          ) : null}
        </div>
        <EvidenceRail items={evidenceItems} />
      </div>
    </div>
  );
}
