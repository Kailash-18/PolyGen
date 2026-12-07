import { Layers } from 'lucide-react';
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

  return (
    <div className="sec">
      <div className="sec__head">
        <h2>
          Active Model <span className="mono">#{cleanId}</span>
        </h2>
        <div className="row">
          {hasPbr && onOpenTextures && (
            <button type="button" onClick={onOpenTextures} className="btn btn--sm">
              <Layers className="w-3.5 h-3.5" />
              <span>Inspect PBR Maps</span>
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
          <span>QEM Decimation</span>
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
