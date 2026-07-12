import { BuildNext } from "@/components/BuildNext";
import { getBuildNext } from "@/lib/site/generated";

export default function LedgerNextPage() {
  return (
    <div className="page-stack">
      <section className="panel">
        <div className="panel-inner">
          <p className="eyebrow">Build Next</p>
          <h1 className="display-title document-title">Eligible capabilities in current priority order</h1>
          <BuildNext entries={getBuildNext()} />
        </div>
      </section>
    </div>
  );
}
