import {
  CheckCircle2,
  Cpu,
  Layers,
  Activity,
  FileCode,
  Box,
  Zap
} from 'lucide-react';
import type { ModelMetadata } from '../types';

interface AuditViewProps {
  models: ModelMetadata[];
  gpuInfo?: {
    cuda_available: boolean;
    device_name: string;
    device_count?: number;
    memory_allocated_mb?: number;
    memory_reserved_mb?: number;
  };
}

export function AuditView({ models, gpuInfo }: AuditViewProps) {
  const totalFaces = models.reduce((acc, m) => acc + m.stats.faces, 0);
  const avgLatency =
    models.length > 0
      ? (models.reduce((acc, m) => acc + m.duration_seconds, 0) / models.length).toFixed(2)
      : '0.00';

  const stages = [
    {
      title: 'Geometry Reconstruction',
      status: 'READY',
      description: 'Synthesizes watertight manifold 3D meshes and Gemini-guided multi-part assemblies from text prompts.',
      icon: Box
    },
    {
      title: '1024px PBR Baking & KHR Extensions',
      status: 'READY',
      description: 'Bakes Albedo, Tangent Normal, Roughness, and Metalness maps plus KHR_materials_clearcoat / IOR metadata.',
      icon: Layers
    },
    {
      title: 'QEM Decimation & Multi-LOD Chain',
      status: 'READY',
      description: 'Simplifies high-density geometry with Quadric Error Metrics across textured LOD0–LOD3 with Hausdorff bounds.',
      icon: Zap
    },
    {
      title: 'Topology Audit & Physics Colliders',
      status: 'READY',
      description: 'Evaluates Euler characteristic χ, manifold edges, UCX convex hulls, OBB, Inertia Tensor, and Draco ACMR.',
      icon: CheckCircle2
    },
    {
      title: 'Multi-Target Engine & AR Export',
      status: 'READY',
      description: 'Packages GLB, self-contained GLTF, OBJ, Apple AR QuickLook USDZ, Unreal Engine 5 ZIP, and Unity URP Prefabs.',
      icon: FileCode
    }
  ];

  return (
    <div className="wrap route">
      <div className="phead">
        <div>
          <span className="eyebrow">Telemetry</span>
          <h1>Pipeline Telemetry</h1>
          <p className="lede">
            Runtime compute status, asset throughput, and multi-stage generation pipeline health.
          </p>
        </div>

        <div className="phead__aside">
          <div className="board-status-pill">
            <span className="board-status-dot" />
            <span>Operational</span>
          </div>
        </div>
      </div>

      {/* KPI Strip */}
      <div className="board-kpi-grid">
        <div className="board-kpi-card stagger-item" style={{ '--stagger': 0 } as React.CSSProperties}>
          <div className="board-kpi-top">
            <span>Compute Device</span>
            <Cpu className="w-4 h-4 muted" />
          </div>
          <b className="mono">{gpuInfo?.cuda_available ? gpuInfo.device_name : 'CPU / Hybrid'}</b>
          <small className="muted">Active inference backend</small>
        </div>

        <div className="board-kpi-card stagger-item" style={{ '--stagger': 1 } as React.CSSProperties}>
          <div className="board-kpi-top">
            <span>Generated Assets</span>
            <Box className="w-4 h-4 muted" />
          </div>
          <b className="mono num">{models.length}</b>
          <small className="muted">Stored in workspace library</small>
        </div>

        <div className="board-kpi-card stagger-item" style={{ '--stagger': 2 } as React.CSSProperties}>
          <div className="board-kpi-top">
            <span>Total Triangles</span>
            <Layers className="w-4 h-4 muted" />
          </div>
          <b className="mono num">{totalFaces.toLocaleString()}</b>
          <small className="muted">Manifold optimized faces</small>
        </div>

        <div className="board-kpi-card stagger-item" style={{ '--stagger': 3 } as React.CSSProperties}>
          <div className="board-kpi-top">
            <span>Avg. Latency</span>
            <Activity className="w-4 h-4 muted" />
          </div>
          <b className="mono num">{avgLatency}s</b>
          <small className="muted">End-to-end generation time</small>
        </div>
      </div>

      {/* Pipeline Stages */}
      <div className="board-panel stagger-item" style={{ '--stagger': 4 } as React.CSSProperties}>
        <div className="board-panel-head">
          <h3>Pipeline Stages</h3>
          <span className="mono small muted">{stages.length} active modules</span>
        </div>

        <div className="board-stage-list">
          {stages.map((item, idx) => {
            const Icon = item.icon;
            return (
              <div key={idx} className="board-stage-row">
                <div className="board-stage-icon">
                  <Icon className="w-4 h-4" />
                </div>
                <div className="board-stage-body">
                  <div className="board-stage-top">
                    <b>{item.title}</b>
                    <span className="board-stage-status mono">
                      <CheckCircle2 className="w-3 h-3" />
                      {item.status}
                    </span>
                  </div>
                  <p className="muted small">{item.description}</p>
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}

export default AuditView;
