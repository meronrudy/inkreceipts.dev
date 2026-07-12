import { notFound } from "next/navigation";

import { getQuestion, listQuestions } from "@/lib/content";
import { renderMdx } from "@/lib/site/mdx";

export function generateStaticParams() {
  return listQuestions().map((question) => ({ id: question.frontmatter.id }));
}

export default async function QuestionDetailPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const question = getQuestion(id);
  if (!question) {
    notFound();
  }

  const body = await renderMdx(question.body);

  return (
    <div className="page-stack">
      <section className="panel">
        <div className="panel-inner">
          <p className="eyebrow">{question.frontmatter.id}</p>
          <h1 className="display-title document-title">{question.frontmatter.title}</h1>
          <p className="lede">{question.frontmatter.summary}</p>
          <div className="spec-grid">
            <div>
              <dt>Status</dt>
              <dd>{question.frontmatter.status.toUpperCase()}</dd>
            </div>
            <div>
              <dt>Owner</dt>
              <dd>{question.frontmatter.owner}</dd>
            </div>
            <div>
              <dt>Affects</dt>
              <dd>{question.frontmatter.affects.join(", ")}</dd>
            </div>
          </div>
        </div>
      </section>
      <section className="panel">
        <div className="panel-inner prose-shell">{body}</div>
      </section>
    </div>
  );
}
