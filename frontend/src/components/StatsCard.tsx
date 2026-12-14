import { Layers, CheckCircle2 } from 'lucide-react';
import type { ModelMetadata } from '../types';

interface StatsCardProps {
  model: ModelMetadata | null;
  apiBase?: string;
  onOpenTextures?: () => void;
}

export function StatsCard({ model, onOpenTextures }: StatsCardProps) {
  if (!model) return null;

  const hasPbr = !!(model.textures && Object.keys(model.textures).length > 0);
  const cleanId = (model.model_id || '').replace(/^week\d+_?/i, '');

  const bounds = model.stats.bounds;
  let dimsText = '2.0 × 2.0 × 2.0 m';
  if (bounds && bounds.length === 2 && bounds[0].length === 3 && bounds[1].length === 3) {
    const dx = Math.abs(bounds[1][0] - bounds[0][0]).toFixed(2);
    const dy = Math.abs(bounds[1][1] - bounds[0][1]).toFixed(2);
    const dz = Math.abs(bounds[1][2] - bounds[0][2]).toFixed(2);
    dimsText = `${dx} × ${dy} × ${dz} m`;
  }

  const beforeFaces = model.decimation?.before_faces ?? model.stats.faces;
  const afterFaces = model.decimation?.after_faces ?? model.stats.faces;
  const qemLabel =
    beforeFaces > afterFaces
      ? `${beforeFaces.toLocaleString()} → ${afterFaces.toLocaleString()} (${model.decimation.reduction_percentage})`
      : model.decimation?.reduction_percentage || '0.0%';

  return (
    <div className="sec">
      <div className="sec__head">
        <h2>
          Active Model <span className="mono">#{cleanId}</span>
        </h2>
        <div className="row">
          <span className="badge badge--ok">
            <CheckCircle2 className="w-3 h-3" />
            <span>{model.stats.is_watertight ? 'Watertight' : 'Manifold UV'}</span>
          </span>
          <span className="badge mono">{dimsText}</span>
          {hasPbr && onOpenTextures && (
            <button type="button" onClick={onOpenTextures} className="btn btn--sm glossy-btn">
              <Layers className="w-3.5 h-3.5" />
              <span>Inspect 4x 1024px PBR Maps</span>
            </button>
          )}
        </div>
      </div>

      <div className="grid g4">
        <div className="card metric stagger-item" style={{ '--stagger': 0 } as React.CSSProperties}>
          <b className="num">{model.stats.faces.toLocaleString()}</b>
          <span>Triangles</span>
        </div>
        <div className="card metric stagger-item" style={{ '--stagger': 1 } as React.CSSProperties}>
          <b className="num">{model.stats.vertices.toLocaleString()}</b>
          <span>Vertices</span>
        </div>
        <div className="card metric metric--ok stagger-item" style={{ '--stagger': 2 } as React.CSSProperties}>
          <b className="num">{model.decimation?.reduction_percentage || '0.0%'}</b>
          <span className="mono">{qemLabel}</span>
        </div>
        <div className="card metric stagger-item" style={{ '--stagger': 3 } as React.CSSProperties}>
          <b className="num">{model.duration_seconds}s</b>
          <span>Pipeline Latency</span>
        </div>
      </div>
    </div>
  );
}

export default StatsCard;
