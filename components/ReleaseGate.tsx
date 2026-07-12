type ReleaseGateProps = {
  items: string[];
};

export function ReleaseGate({ items }: ReleaseGateProps) {
  return (
    <ul className="checklist">
      {items.map((item) => (
        <li key={item} className="checklist__item">
          <span className="checklist__box" aria-hidden="true" />
          <span>{item}</span>
        </li>
      ))}
    </ul>
  );
}
