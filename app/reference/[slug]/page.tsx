import Link from "next/link";
import { notFound } from "next/navigation";

import { getReferencePage, listReferencePages, listReleases, withoutIndex } from "@/lib/content";
import { renderMdx } from "@/lib/site/mdx";
import {
  getAiRiskProfileSchemaReference,
  getCliHelpReference,
  getFindingCodesReference,
  getPublicEnumsReference,
  getPythonApiReference,
  getVersionMatrixReference,
  schemaFieldRows
} from "@/lib/site/reference";

export function generateStaticParams() {
  return withoutIndex(listReferencePages()).map((document) => ({ slug: document.frontmatter.slug }));
}

export default async function ReferenceDetailPage({ params }: { params: Promise<{ slug: string }> }) {
  const { slug } = await params;
  const reference = getReferencePage(slug);
  if (!reference) {
    notFound();
  }

  const body = await renderMdx(reference.body);
  const pythonApi = getPythonApiReference();
  const findingCodes = getFindingCodesReference();
  const enumData = getPublicEnumsReference();
  const versionMatrix = getVersionMatrixReference();
  const fieldRows = schemaFieldRows();
  const aiRiskSchema = getAiRiskProfileSchemaReference();

  return (
    <div className="page-stack">
      <section className="panel">
        <div className="panel-inner">
          <p className="eyebrow">Reference</p>
          <h1 className="display-title document-title">{reference.frontmatter.title}</h1>
          <p className="lede">{reference.frontmatter.summary}</p>
        </div>
      </section>
      <section className="panel">
        <div className="panel-inner prose-shell">
          {body}
          {slug === "python" ? (
            <div className="reference-block">
              <h2 className="content-h2">Public exports</h2>
              <ul className="content-list columns-two">
                {pythonApi.exports.map((exportName) => (
                  <li key={exportName}>{exportName}</li>
                ))}
              </ul>
            </div>
          ) : null}
          {slug === "cli" ? (
            <div className="reference-block">
              <h2 className="content-h2">CLI help</h2>
              <pre className="content-code-block">{getCliHelpReference().trim()}</pre>
            </div>
          ) : null}
          {slug === "schema" ? (
            <div className="reference-block">
              <h2 className="content-h2">Generated schemas</h2>
              <ul className="content-list">
                <li>
                  <Link href="/generated/receipt-v0.1.json">receipt-v0.1.json</Link>
                </li>
                <li>
                  <Link href="/generated/underwriting-profile-v0.1.json">underwriting-profile-v0.1.json</Link>
                </li>
                <li>
                  <Link href="/generated/ai-risk-profile-v0.1.json">ai-risk-profile-v0.1.json</Link>
                </li>
              </ul>
              <p className="content-p">AI risk profile title: {(aiRiskSchema.title as string | undefined) ?? "Unavailable"}</p>
            </div>
          ) : null}
          {slug === "fields" ? (
            <div className="reference-block">
              <h2 className="content-h2">Top-level receipt fields</h2>
              <div className="table-shell">
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>Field</th>
                      <th>Type</th>
                      <th>Required</th>
                    </tr>
                  </thead>
                  <tbody>
                    {fieldRows.map((row) => (
                      <tr key={row.name}>
                        <td>{row.name}</td>
                        <td>{row.type}</td>
                        <td>{row.required ? "Yes" : "No"}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          ) : null}
          {slug === "enums" ? (
            <div className="reference-block">
              <h2 className="content-h2">Public enums</h2>
              <div className="card-grid card-grid--double">
                {Object.entries(enumData).map(([name, values]) => (
                  <article key={name} className="record-card">
                    <h3 className="record-card__title">{name}</h3>
                    <ul className="content-list">
                      {values.map((value) => (
                        <li key={value}>{value}</li>
                      ))}
                    </ul>
                  </article>
                ))}
              </div>
            </div>
          ) : null}
          {slug === "errors" ? (
            <div className="reference-block">
              <h2 className="content-h2">Finding codes</h2>
              <div className="table-shell">
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>Code</th>
                      <th>Category</th>
                      <th>Severity</th>
                      <th>Meaning</th>
                      <th>Required fields</th>
                    </tr>
                  </thead>
                  <tbody>
                    {Object.entries(findingCodes).map(([code, metadata]) => (
                      <tr key={code}>
                        <td>{code}</td>
                        <td>{metadata.category}</td>
                        <td>{metadata.default_severity}</td>
                        <td>{metadata.normative_meaning}</td>
                        <td>{metadata.required_fields.join(", ") || "none"}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          ) : null}
          {slug === "exit-codes" ? (
            <div className="reference-block">
              <h2 className="content-h2">Exit semantics</h2>
              <ul className="content-list">
                <li>`verify`: `0` pass, `2` invalid input, `3` schema/profile invalid, `4` integrity failure, `5` signature failure, `6` warning escalation, `7` unsupported profile, `10` internal error.</li>
                <li>`validate`: aggregate result across files using the same Python-side exit-code priority.</li>
                <li>`verify-batch`: aggregate result across files using the same Python-side exit-code priority.</li>
                <li>`doctor`: `0` when the local environment is ready, `6` when warnings are escalated through the verification exit-code policy.</li>
              </ul>
            </div>
          ) : null}
          {slug === "versions" ? (
            <div className="reference-block">
              <h2 className="content-h2">Version matrix</h2>
              <div className="spec-grid">
                <div>
                  <dt>Package</dt>
                  <dd>{versionMatrix.package}</dd>
                </div>
                <div>
                  <dt>Version</dt>
                  <dd>{versionMatrix.version}</dd>
                </div>
                <div>
                  <dt>Requires Python</dt>
                  <dd>{versionMatrix.requires_python}</dd>
                </div>
                <div>
                  <dt>Supported Python</dt>
                  <dd>{versionMatrix.supported_python.join(", ")}</dd>
                </div>
              </div>
              <h3 className="content-h3">Documentation releases</h3>
              <ul className="content-list">
                {listReleases().map((release) => (
                  <li key={release.frontmatter.id}>
                    {release.frontmatter.title} ({release.frontmatter.status})
                  </li>
                ))}
              </ul>
              <p className="content-p">
                Current repo note: package metadata, CI, and generated references align on Python {versionMatrix.requires_python}.
              </p>
            </div>
          ) : null}
        </div>
      </section>
    </div>
  );
}
