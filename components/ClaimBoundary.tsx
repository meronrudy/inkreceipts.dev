type ClaimBoundaryProps = {
  proves: string[];
  doesNotProve: string[];
};

export function ClaimBoundary({ proves, doesNotProve }: ClaimBoundaryProps) {
  return (
    <div className="claim-boundary">
      <section className="claim-boundary__panel">
        <p className="eyebrow">Proves</p>
        <ul className="content-list">
          {proves.map((item) => (
            <li key={item}>{item}</li>
          ))}
        </ul>
      </section>
      <section className="claim-boundary__panel claim-boundary__panel--warn">
        <p className="eyebrow">Does Not Prove</p>
        <ul className="content-list">
          {doesNotProve.map((item) => (
            <li key={item}>{item}</li>
          ))}
        </ul>
      </section>
    </div>
  );
}
