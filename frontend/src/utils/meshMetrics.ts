export function formatDimensionsMeters(bounds: number[][] | null | undefined): string {
  if (!bounds || bounds.length < 2) return '--';
  const [min, max] = bounds;
  const dx = Math.abs((max[0] ?? 0) - (min[0] ?? 0));
  const dy = Math.abs((max[1] ?? 0) - (min[1] ?? 0));
  const dz = Math.abs((max[2] ?? 0) - (min[2] ?? 0));
  return `${dx.toFixed(2)} x ${dy.toFixed(2)} x ${dz.toFixed(2)} m`;
}

export function formatReductionPercent(beforeFaces: number, afterFaces: number): string {
  if (beforeFaces <= 0) return '0.0%';
  const pct = Math.max(0, (1 - afterFaces / beforeFaces) * 100);
  return `${pct.toFixed(2)}%`;
}

export function formatBytesCompact(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

export function classifyEulerTopology(chi: number, nonManifoldEdges: number): string {
  if (nonManifoldEdges === 0 && chi === 2) return 'Closed Genus-0 Manifold';
  if (nonManifoldEdges === 0) return `Manifold (chi=${chi})`;
  return `Non-Manifold (${nonManifoldEdges} edges)`;
}
