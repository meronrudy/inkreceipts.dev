import { OpenQuestion } from "@/components/OpenQuestion";
import { listQuestions } from "@/lib/content";

export default function QuestionsIndexPage() {
  const questions = listQuestions();

  return (
    <div className="page-stack">
      <section className="panel">
        <div className="panel-inner">
          <p className="eyebrow">Open Questions</p>
          <h1 className="display-title document-title">Questions that still gate capabilities</h1>
        </div>
      </section>
      <section className="stack-md">
        {questions.map((question) => (
          <OpenQuestion key={question.frontmatter.id} question={question} />
        ))}
      </section>
    </div>
  );
}
