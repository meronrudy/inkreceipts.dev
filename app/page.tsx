import Link from "next/link";

import { BuildNext } from "@/components/BuildNext";
import { CapabilityGraph } from "@/components/CapabilityGraph";
import { ClaimBoundary } from "@/components/ClaimBoundary";
import { DecisionReceipt } from "@/components/DecisionReceipt";
import { DocumentCard } from "@/components/DocumentCard";
import { VerificationOutput } from "@/components/VerificationOutput";
import { getBuildGuide, getProveGuide, getSpecification, listDecisions } from "@/lib/content";
import { getBuildNext, getDependencyGraph, getRuntimeArtifacts, getSiteState } from "@/lib/site/generated";

function homepageTaskCards() {
  const receipt = getBuildGuide("recommendation");
  const verify = getProveGuide("verify");
  const tamper = getProveGuide("tamper");
  const chains = getBuildGuide("chains");
  const disclosure = getBuildGuide("disclosure");
  const conformance = getSpecification("conformance");

  return [
    receipt && {
      href: "/build/recommendation",
      title: "Issue an underwriting receipt",
      summary: receipt.frontmatter.summary
    },
    verify && {
      href: "/prove/verify",
      title: "Verify a receipt",
      summary: verify.frontmatter.summary
    },
    tamper && {
      href: "/prove/tamper",
      title: "Detect tampering",
      summary: tamper.frontmatter.summary
    },
    chains && {
      href: "/build/chains",
      title: "Link an underwriting chain",
      summary: chains.frontmatter.summary
    },
    disclosure && {
      href: "/build/disclosure",
      title: "Share a restricted receipt",
      summary: disclosure.frontmatter.summary
    },
    conformance && {
      href: "/rely/conformance",
      title: "Implement an independent verifier",
      summary: conformance.frontmatter.summary
    }
  ].filter(Boolean) as Array<{ href: string; title: string; summary: string }>;
}

export default function HomePage() {
  const siteState = getSiteState();
  const runtimeArtifacts = getRuntimeArtifacts();
  const buildNext = getBuildNext();
  const graph = getDependencyGraph();
  const recentDecisions = listDecisions()
    .filter((decision) => decision.frontmatter.status !== "reserved")
    .sort(
      (left, right) =>
        right.frontmatter.date.localeCompare(left.frontmatter.date) ||
        right.frontmatter.id.localeCompare(left.frontmatter.id)
    )
    .slice(0, 3);
  const taskCards = homepageTaskCards();

  return (
    <div className="page-stack">
      <section className="panel hero-panel animate-rise">
        <div className="panel-inner hero-grid">
          <div className="stack-md">
            <p className="eyebrow">Ink Receipts Docs</p>
            <h1 className="display-title">Evidence for consequential underwriting actions.</h1>
            <p className="lede hero-copy">
              Issue a structured receipt, verify its integrity, inspect its trust status, and show exactly what changed
              when verification fails.
            </p>
            <div className="action-row">
              <Link href="/prove" className="site-button">
                Run the five-minute proof
              </Link>
              <Link href="/prove/verify" className="site-button site-button--ghost">
                Verify a receipt
              </Link>
              <Link href="/ledger/next" className="site-button site-button--ghost">
                See what gets built next
              </Link>
            </div>
            <ClaimBoundary
              proves={[
                "The observed receipt payload matches the payload covered by the signature.",
                "The verifier can isolate the changed path when integrity fails."
              ]}
              doesNotProve={[
                "The signer was legally authorized.",
                "The evidence was truthful.",
                "The underwriting decision was fair or compliant."
              ]}
            />
          </div>
          <div className="stack-md">
            <VerificationOutput
              command={runtimeArtifacts.demo_command || "python -m inkreceipts demo underwriting --out receipts"}
              output={runtimeArtifacts.verify_pass || "Generated verification output will appear here after artifact generation."}
            />
            <VerificationOutput output={runtimeArtifacts.verify_fail || "Generated failure output will appear here after tamper verification."} />
          </div>
        </div>
      </section>

      <section className="panel">
        <div className="panel-inner">
          <p className="eyebrow">Five-Minute Proof</p>
          <h2 className="section-title">See the whole thesis in one loop.</h2>
          <div className="sequence-row">
            {["Issue", "Verify", "Inspect", "Tamper", "Verify failure"].map((step, index) => (
              <div key={step} className="sequence-step">
                <span className="sequence-step__number">{index + 1}</span>
                <span>{step}</span>
              </div>
            ))}
          </div>
          <VerificationOutput
            command="python -m inkreceipts tamper receipts/underwriting-quote.json --set outcome.premium=12000.00"
            output={runtimeArtifacts.verify_fail || "Tamper output will render here after artifact generation."}
          />
          <div className="action-row">
            <Link href="/prove/tamper" className="site-button">
              Open the complete proof
            </Link>
          </div>
        </div>
      </section>

      <section className="panel">
        <div className="panel-inner">
          <p className="eyebrow">What Are You Trying To Prove?</p>
          <div className="card-grid card-grid--triple">
            {taskCards.map((card) => (
              <DocumentCard key={card.href} href={card.href} title={card.title} summary={card.summary} eyebrow="Task" />
            ))}
          </div>
        </div>
      </section>

      <section className="panel">
        <div className="panel-inner">
          <p className="eyebrow">Current Product State</p>
          <div className="stats-grid">
            <article className="stat-tile">
              <span className="stat-tile__label">SDK release</span>
              <strong>{siteState.current_state.sdk_release}</strong>
            </article>
            <article className="stat-tile">
              <span className="stat-tile__label">Verified capabilities</span>
              <strong>{siteState.current_state.verified_capabilities}</strong>
            </article>
            <article className="stat-tile">
              <span className="stat-tile__label">Capabilities ready to build</span>
              <strong>{siteState.current_state.capabilities_ready_to_build}</strong>
            </article>
            <article className="stat-tile">
              <span className="stat-tile__label">Capabilities in implementation</span>
              <strong>{siteState.current_state.capabilities_in_implementation}</strong>
            </article>
            <article className="stat-tile">
              <span className="stat-tile__label">Capabilities under assurance</span>
              <strong>{siteState.current_state.capabilities_under_assurance}</strong>
            </article>
            <article className="stat-tile">
              <span className="stat-tile__label">Blocking questions</span>
              <strong>{siteState.current_state.blocking_questions}</strong>
            </article>
            <article className="stat-tile">
              <span className="stat-tile__label">Published test vectors</span>
              <strong>{siteState.current_state.published_test_vectors}</strong>
            </article>
            <article className="stat-tile">
              <span className="stat-tile__label">Independent verifiers</span>
              <strong>{siteState.current_state.independent_verifiers}</strong>
            </article>
          </div>
        </div>
      </section>

      <div className="two-column">
        <section className="panel">
          <div className="panel-inner">
            <p className="eyebrow">Build Next</p>
            <h2 className="section-title">What the project builds next</h2>
            <BuildNext entries={buildNext} compact />
            <div className="action-row">
              <Link href="/ledger/next" className="site-button site-button--ghost">
                Open the complete Build Ledger
              </Link>
            </div>
          </div>
        </section>

        <section className="panel">
          <div className="panel-inner">
            <p className="eyebrow">Decision Receipts</p>
            <h2 className="section-title">Recent accepted or deferred decisions</h2>
            <div className="stack-md">
              {recentDecisions.map((decision) => (
                <DecisionReceipt key={decision.frontmatter.id} decision={decision} />
              ))}
            </div>
            <div className="action-row">
              <Link href="/ledger/decisions" className="site-button site-button--ghost">
                View all decisions
              </Link>
            </div>
          </div>
        </section>
      </div>

      <section className="panel">
        <div className="panel-inner">
          <p className="eyebrow">Capability Graph</p>
          <h2 className="section-title">Dependency structure</h2>
          <CapabilityGraph graph={graph} />
        </div>
      </section>

      <section className="panel">
        <div className="panel-inner">
          <p className="eyebrow">Evidence Health</p>
          <div className="health-grid">
            {siteState.evidence_health.map((item) => (
              <article key={item.label} className="record-card">
                <div className="record-card__header">
                  <p className="record-card__id">{item.label}</p>
                  <span className={`status-badge status-badge--${item.state}`}>{item.state.toUpperCase()}</span>
                </div>
                <p className="record-card__meta">
                  {item.current}/{item.total}
                </p>
                <p className="lede compact">{item.detail}</p>
              </article>
            ))}
          </div>
        </div>
      </section>
    </div>
  );
}
