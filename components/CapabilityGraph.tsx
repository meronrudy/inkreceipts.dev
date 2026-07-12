import type { DependencyGraphData } from "@/lib/site/generated";

type CapabilityGraphProps = {
  graph: DependencyGraphData;
};

type PositionedNode = DependencyGraphData["nodes"][number] & {
  x: number;
  y: number;
};

function positionGraph(graph: DependencyGraphData): PositionedNode[] {
  const parentMap = new Map<string, string[]>();
  for (const edge of graph.edges) {
    parentMap.set(edge.to, [...(parentMap.get(edge.to) ?? []), edge.from]);
  }

  const levelCache = new Map<string, number>();
  function levelFor(nodeId: string): number {
    const cached = levelCache.get(nodeId);
    if (cached !== undefined) {
      return cached;
    }
    const parents = parentMap.get(nodeId) ?? [];
    const level = parents.length === 0 ? 0 : Math.max(...parents.map(levelFor)) + 1;
    levelCache.set(nodeId, level);
    return level;
  }

  const grouped = new Map<number, DependencyGraphData["nodes"]>();
  for (const node of graph.nodes) {
    const level = levelFor(node.id);
    grouped.set(level, [...(grouped.get(level) ?? []), node]);
  }

  const positioned: PositionedNode[] = [];
  for (const [level, nodes] of [...grouped.entries()].sort((a, b) => a[0] - b[0])) {
    nodes
      .sort((left, right) => left.id.localeCompare(right.id))
      .forEach((node, index) => {
        positioned.push({
          ...node,
          x: 40 + level * 220,
          y: 30 + index * 118
        });
      });
  }

  return positioned;
}

export function CapabilityGraph({ graph }: CapabilityGraphProps) {
  const positioned = positionGraph(graph);
  const positionById = new Map(positioned.map((node) => [node.id, node]));
  const width = Math.max(...positioned.map((node) => node.x), 0) + 220;
  const height = Math.max(...positioned.map((node) => node.y), 0) + 120;

  return (
    <div className="graph-shell">
      <svg viewBox={`0 0 ${width} ${height}`} className="graph-svg" role="img" aria-label="Capability dependency graph">
        {graph.edges.map((edge) => {
          const from = positionById.get(edge.from);
          const to = positionById.get(edge.to);
          if (!from || !to) {
            return null;
          }
          return (
            <path
              key={`${edge.from}-${edge.to}`}
              d={`M ${from.x + 170} ${from.y + 28} C ${from.x + 200} ${from.y + 28} ${to.x - 30} ${to.y + 28} ${to.x} ${
                to.y + 28
              }`}
              className="graph-edge"
            />
          );
        })}
        {positioned.map((node) => (
          <a key={node.id} href={node.href}>
            <rect x={node.x} y={node.y} rx="18" ry="18" width="170" height="56" className="graph-node" />
            <text x={node.x + 16} y={node.y + 24} className="graph-node__id">
              {node.id}
            </text>
            <text x={node.x + 16} y={node.y + 42} className="graph-node__title">
              {node.title}
            </text>
          </a>
        ))}
      </svg>
    </div>
  );
}
