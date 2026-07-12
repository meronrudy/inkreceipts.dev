type EvidenceRailProps = {
  items: Array<{
    label: string;
    state: string;
    detail: string;
  }>;
};

export function EvidenceRail({ items }: EvidenceRailProps) {
  return (
    <aside className="panel evidence-rail" id="evidence">
      <div className="panel-inner">
        <p className="eyebrow">Evidence</p>
        <div className="stack-sm">
          {items.map((item) => (
            <article key={item.label} className="evidence-row">
              <div>
                <p className="evidence-row__label">{item.label}</p>
                <p className="evidence-row__detail">{item.detail}</p>
              </div>
              <span className={`status-badge status-badge--${item.state.toLowerCase()}`}>{item.state}</span>
            </article>
          ))}
        </div>
      </div>
    </aside>
  );
}
