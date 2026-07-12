import Link from "next/link";

import type { ParsedDocument } from "@/lib/content";
import type { QuestionFrontmatter } from "@/lib/content/schema";

type OpenQuestionProps = {
  question: ParsedDocument<QuestionFrontmatter>;
};

export function OpenQuestion({ question }: OpenQuestionProps) {
  return (
    <article className="record-card">
      <div className="record-card__header">
        <p className="record-card__id">{question.frontmatter.id}</p>
        <span className={`status-badge status-badge--${question.frontmatter.status}`}>{question.frontmatter.status.toUpperCase()}</span>
      </div>
      <h3 className="record-card__title">
        <Link href={`/ledger/questions/${question.frontmatter.id}`}>{question.frontmatter.title}</Link>
      </h3>
      <p className="lede compact">{question.frontmatter.summary}</p>
    </article>
  );
}
