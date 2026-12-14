import { useEffect, useState, useCallback } from 'react';
import {
  X,
  Cpu,
  Layers,
  ShieldCheck,
  PackageCheck,
  Palette,
  Scale,
  Download,
  Eye,
  CheckCircle2,
  AlertTriangle,
  Box
} from 'lucide-react';
import type {
  ModelMetadata,
  EngineeringReport,
  LodSpec,
  ColliderPrimitiveSpec,
  PbrPresetItem
} from '../types';

type EngineTab = 'engineering' | 'lods' | 'materials' | 'exports';

interface EnginePipelineModalProps {
  model: ModelMetadata;
  apiBase: string;
  activeLod: string;
  showCollider: boolean;
  onSelectLod: (lodLevel: string, lodUrl: string) => void;
  onColliderReady: (colliderUrl: string, showNow?: boolean) => void;
  onModelUpdated: (updated: Partial<ModelMetadata>) => void;
  onClose: () => void;
}

const MATERIAL_DENSITIES = [
  { id: 'pla', label: 'PLA Polymer (1240 kg/m³)', density: 1240 },
  { id: 'carbon', label: 'Carbon Fiber (1600 kg/m³)', density: 1600 },
  { id: 'aluminum', label: 'Aluminum 6061 (2700 kg/m³)', density: 2700 },
  { id: 'titanium', label: 'Titanium Ti-6Al-4V (4430 kg/m³)', density: 4430 },
  { id: 'steel', label: 'Structural Steel (7850 kg/m³)', density: 7850 }
];

export function EnginePipelineModal({
  model,
  apiBase,
  activeLod,
  showCollider,
  onSelectLod,
  onColliderReady,
  onModelUpdated,
  onClose
}: EnginePipelineModalProps) {
  const [tab, setTab] = useState<EngineTab>('engineering');
  const [report, setReport] = useState<EngineeringReport | null>(null);
  const [loadingReport, setLoadingReport] = useState(true);
  const [density, setDensity] = useState(2700);
  const [busyAction, setBusyAction] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const [lods, setLods] = useState<Record<string, LodSpec> | null>(model.lods || null);
  const [lodUrls, setLodUrls] = useState<Record<string, string> | null>(model.lod_urls || null);
  const [colliders, setColliders] = useState<Record<string, ColliderPrimitiveSpec> | null>(null);
  const [colliderUrl, setColliderUrl] = useState<string | null>(model.collider_glb_url || null);

  const [presets, setPresets] = useState<PbrPresetItem[]>([]);
  const [appliedPreset, setAppliedPreset] = useState<string | null>(model.applied_preset || null);
  const [khrExtensions, setKhrExtensions] = useState<Record<string, Record<string, unknown>> | null>(null);

  const [usdzInfo, setUsdzInfo] = useState<{ download_url: string; file_size_bytes: number } | null>(null);
  const [ue5Info, setUe5Info] = useState<{ download_url: string; file_count: number; package_filename: string } | null>(null);
  const [unityInfo, setUnityInfo] = useState<{ download_url: string; file_count: number; package_filename: string } | null>(null);

  const fetchEngineeringReport = useCallback(async (matDensity: number) => {
    setLoadingReport(true);
    setErrorMsg(null);
    try {
      const res = await fetch(`${apiBase}/api/models/${model.model_id}/engineering?density_kg_m3=${matDensity}`);
      if (!res.ok) throw new Error(`Audit failed (${res.status})`);
      const data: EngineeringReport = await res.json();
      setReport(data);
      if (data.lods) setLods(data.lods);
      if (data.lod_urls) setLodUrls(data.lod_urls);
      if (data.collision_manifest) setColliders(data.collision_manifest);
      if (data.collider_glb_url) setColliderUrl(data.collider_glb_url);
      if (data.applied_preset) setAppliedPreset(data.applied_preset);
      if (data.khr_extensions) setKhrExtensions(data.khr_extensions);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : 'Unable to load engineering audit');
    } finally {
      setLoadingReport(false);
    }
  }, [apiBase, model.model_id]);

  useEffect(() => {
    fetchEngineeringReport(density);
  }, [fetchEngineeringReport, density]);

  useEffect(() => {
    fetch(`${apiBase}/api/materials/presets`)
      .then((r) => (r.ok ? r.json() : null))
      .then((d) => {
        if (d?.presets) setPresets(d.presets);
      })
      .catch(() => undefined);
  }, [apiBase]);

  const handleGenerateLods = async () => {
    setBusyAction('lods');
    setErrorMsg(null);
    try {
      const res = await fetch(`${apiBase}/api/lod/generate/${model.model_id}`, { method: 'POST' });
      if (!res.ok) throw new Error(`LOD build failed (${res.status})`);
      const data = await res.json();
      setLods(data.specifications);
      setLodUrls(data.lod_urls);
      onModelUpdated({ lods: data.specifications, lod_urls: data.lod_urls });
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : 'Failed to build LOD chain');
    } finally {
      setBusyAction(null);
    }
  };

  const handleGenerateCollision = async () => {
    setBusyAction('collision');
    setErrorMsg(null);
    try {
      const res = await fetch(`${apiBase}/api/collision/generate/${model.model_id}`, { method: 'POST' });
      if (!res.ok) throw new Error(`Collider generation failed (${res.status})`);
      const data = await res.json();
      setColliders(data.collision_manifest);
      setColliderUrl(data.collider_glb_url);
      onColliderReady(data.collider_glb_url, true);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : 'Failed to compute colliders');
    } finally {
      setBusyAction(null);
    }
  };

  const handleApplyPreset = async (presetId: string) => {
    setBusyAction(`preset:${presetId}`);
    setErrorMsg(null);
    try {
      const res = await fetch(`${apiBase}/api/materials/apply/${model.model_id}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ preset_id: presetId })
      });
      if (!res.ok) throw new Error(`Material bake failed (${res.status})`);
      const data = await res.json();
      const cacheBust = `t=${Date.now()}`;
      setAppliedPreset(presetId);
      setKhrExtensions(data.khr_extensions || null);
      onModelUpdated({
        applied_preset: presetId,
        urls: {
          glb: `${data.urls.glb}?${cacheBust}`,
          gltf: `${data.urls.gltf}?${cacheBust}`,
          obj: `${data.urls.obj}?${cacheBust}`
        },
        textures: {
          albedo: `/outputs/${model.model_id}/albedo.png?${cacheBust}`,
          normal: `/outputs/${model.model_id}/normal.png?${cacheBust}`,
          roughness: `/outputs/${model.model_id}/roughness.png?${cacheBust}`,
          metalness: `/outputs/${model.model_id}/metalness.png?${cacheBust}`
        }
      });
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : 'Failed to apply PBR material preset');
    } finally {
      setBusyAction(null);
    }
  };

  const handleBuildGameEngineExport = async (engine: 'unreal' | 'unity') => {
    setBusyAction(`export:${engine}`);
    setErrorMsg(null);
    try {
      const res = await fetch(`${apiBase}/api/export/game-engine/${model.model_id}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ engine, include_lods: true, include_collision: true })
      });
      if (!res.ok) throw new Error(`${engine.toUpperCase()} export failed (${res.status})`);
      const data = await res.json();
      if (engine === 'unreal') setUe5Info(data);
      else setUnityInfo(data);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : `Failed to package ${engine} archive`);
    } finally {
      setBusyAction(null);
    }
  };

  const handleBuildUsdz = async () => {
    setBusyAction('export:usdz');
    setErrorMsg(null);
    try {
      const res = await fetch(`${apiBase}/api/models/${model.model_id}/export/usdz`);
      if (!res.ok) throw new Error(`USDZ export failed (${res.status})`);
      const data = await res.json();
      setUsdzInfo(data);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : 'Failed to package Apple AR USDZ');
    } finally {
      setBusyAction(null);
    }
  };

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className="bom-drawer-card engine-modal-card" onClick={(e) => e.stopPropagation()}>
        <div className="bom-drawer-header">
          <div className="engine-modal-title-group">
            <div className="bom-icon-badge">
              <Cpu className="w-4 h-4 text-emerald-400" />
            </div>
            <div>
              <h3>Engine &amp; Physics Pipeline — #{model.model_id}</h3>
              <p className="muted">
                Topology Audit · Multi-LOD QEM · Convex Colliders · Khronos PBR · UE5 / Unity / AR QuickLook
              </p>
            </div>
          </div>
          <button type="button" onClick={onClose} className="modal-close-btn" title="Close Inspector">
            <X className="w-4 h-4" />
          </button>
        </div>

        <div className="board-filter-tabs">
          <button
            type="button"
            className={`board-filter-tab ${tab === 'engineering' ? 'is-on' : ''}`}
            onClick={() => setTab('engineering')}
          >
            Topology &amp; Physics
          </button>
          <button
            type="button"
            className={`board-filter-tab ${tab === 'lods' ? 'is-on' : ''}`}
            onClick={() => setTab('lods')}
          >
            Multi-LOD ({lods ? Object.keys(lods).length : 0})
          </button>
          <button
            type="button"
            className={`board-filter-tab ${tab === 'materials' ? 'is-on' : ''}`}
            onClick={() => setTab('materials')}
          >
            PBR Finish
          </button>
          <button
            type="button"
            className={`board-filter-tab ${tab === 'exports' ? 'is-on' : ''}`}
            onClick={() => setTab('exports')}
          >
            UE5 / Unity / USDZ
          </button>
        </div>

        {errorMsg && (
          <div className="engine-error-banner">
            <AlertTriangle className="w-3.5 h-3.5" />
            <span>{errorMsg}</span>
          </div>
        )}

        <div className="engine-modal-scroll">
          {tab === 'engineering' && (
            <>
              {loadingReport || !report ? (
                <p className="small muted">Running topological Euler, GPU vertex cache, and rigid-body analysis...</p>
              ) : (
                <>
                  <div className="bom-kpi-grid">
                    <div className="board-kpi-card">
                      <div className="board-kpi-top">
                        <span>Engine Readiness</span>
                        <ShieldCheck className="w-3.5 h-3.5 text-emerald-400" />
                      </div>
                      <b className="mono num">{report.topology_audit.readiness_score_pct}%</b>
                      <small className="muted">
                        Euler χ={report.topology_audit.euler_characteristic} · Non-manifold={report.topology_audit.non_manifold_edges}
                      </small>
                    </div>

                    <div className="board-kpi-card">
                      <div className="board-kpi-top">
                        <span>GPU Cache &amp; Draco</span>
                        <Layers className="w-3.5 h-3.5 text-indigo-400" />
                      </div>
                      <b className="mono num">{report.draco_compression.space_saving_pct}% saved</b>
                      <small className="muted">
                        ACMR={report.gpu_vertex_cache.acmr_fifo32} · Open edges={report.topology_audit.open_boundary_edges}
                      </small>
                    </div>

                    <div className="board-kpi-card">
                      <div className="board-kpi-top">
                        <span>Rigid-Body Mass</span>
                        <Scale className="w-3.5 h-3.5 text-amber-400" />
                      </div>
                      <b className="mono num">{report.rigid_body.mass_kg.toLocaleString()} kg</b>
                      <small className="muted">
                        Tipping {report.rigid_body.stability_tipping_angle_deg}° ({report.rigid_body.is_stable ? 'Stable' : 'Top-Heavy'})
                      </small>
                    </div>
                  </div>

                  <div className="engine-panel-box">
                    <div className="engine-row-between">
                      <div>
                        <div className="small">
                          <b>Material Density &amp; CoM Inertia</b>
                          <span className="mono muted" style={{ marginLeft: 8 }}>
                            CoM [{report.rigid_body.center_of_mass.join(', ')}] m · Vol {report.rigid_body.volume_m3} m³
                          </span>
                        </div>
                        <div className="mono small muted" style={{ marginTop: 4 }}>
                          Principal Moments I=[{report.rigid_body.principal_moments.join(', ')}]
                        </div>
                      </div>

                      <select
                        aria-label="Material Density"
                        value={density}
                        onChange={(e) => setDensity(Number(e.target.value))}
                        className="engine-select"
                      >
                        {MATERIAL_DENSITIES.map((d) => (
                          <option key={d.id} value={d.density}>
                            {d.label}
                          </option>
                        ))}
                      </select>
                    </div>
                  </div>

                  <div className="engine-panel-box">
                    <div className="engine-row-between">
                      <div>
                        <div className="small"><b>Physics Collision Proxies (UCX / OBB / Capsule)</b></div>
                        <div className="small muted">
                          Generates Unreal UCX hulls and a live WebGL wireframe collider proxy.
                        </div>
                      </div>
                      <div className="engine-actions-row">
                        {colliderUrl && (
                          <button
                            type="button"
                            onClick={() => onColliderReady(colliderUrl, !showCollider)}
                            className={`btn btn--sm ${showCollider ? 'btn--primary' : ''}`}
                          >
                            <Box className="w-3.5 h-3.5" />
                            <span>{showCollider ? 'Hide 3D Collider' : 'Show 3D Collider'}</span>
                          </button>
                        )}
                        <button
                          type="button"
                          onClick={handleGenerateCollision}
                          disabled={busyAction === 'collision'}
                          className="btn btn--sm btn--primary"
                        >
                          <span>{busyAction === 'collision' ? 'Computing...' : 'Compute Colliders'}</span>
                        </button>
                      </div>
                    </div>

                    {colliders && (
                      <div className="engine-collider-grid">
                        {Object.entries(colliders).map(([key, spec]) => (
                          <div key={key} className="engine-collider-card">
                            <div className="engine-collider-id mono">{spec.engine_identifier}</div>
                            <div className="muted">{spec.collider_type.replace('_', ' ')}</div>
                            <div className="mono">
                              {spec.vertex_count}v / {spec.face_count}f · Vol {spec.volume}
                            </div>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                </>
              )}
            </>
          )}

          {tab === 'lods' && (
            <>
              <div className="engine-row-between">
                <div>
                  <div className="small"><b>QEM Multi-LOD Hierarchy (LOD0 → LOD3)</b></div>
                  <div className="small muted">
                    Decimates while preserving UVs and 1024px PBR textures. Switch levels directly in the 3D viewport.
                  </div>
                </div>
                <button
                  type="button"
                  onClick={handleGenerateLods}
                  disabled={busyAction === 'lods'}
                  className="btn btn--sm btn--primary"
                >
                  <Layers className="w-3.5 h-3.5" />
                  <span>{busyAction === 'lods' ? 'Generating LODs...' : lods ? 'Rebuild LOD Chain' : 'Generate Multi-LODs'}</span>
                </button>
              </div>

              {lods && lodUrls ? (
                <div className="engine-lod-list">
                  {Object.entries(lods).map(([level, spec]) => {
                    const url = lodUrls[level];
                    const isActive = activeLod === level;
                    return (
                      <div key={level} className="engine-lod-row">
                        <div className="engine-actions-row">
                          <span className={`badge ${isActive ? 'badge--ok' : ''}`}>{level}</span>
                          <div>
                            <div className="small mono">
                              <b>{spec.face_count.toLocaleString()} tris</b> · {spec.vertex_count.toLocaleString()} verts
                            </div>
                            <div className="small muted">
                              Reduction: {spec.reduction_percentage} · Hausdorff Error: {spec.hausdorff_error} · Screen ≥ {spec.screen_size_threshold}
                            </div>
                          </div>
                        </div>

                        <div className="engine-actions-row">
                          {url && (
                            <>
                              <button
                                type="button"
                                onClick={() => onSelectLod(level, url)}
                                className={`btn btn--sm ${isActive ? 'btn--primary' : ''}`}
                              >
                                <Eye className="w-3.5 h-3.5" />
                                <span>{isActive ? 'Viewing' : 'Preview 3D'}</span>
                              </button>
                              <a
                                href={`${apiBase}${url}`}
                                download={`${model.model_id}_${level.toLowerCase()}.glb`}
                                className="btn btn--sm"
                              >
                                <Download className="w-3.5 h-3.5" />
                                <span>GLB</span>
                              </a>
                            </>
                          )}
                        </div>
                      </div>
                    );
                  })}
                </div>
              ) : (
                <div className="engine-panel-box small muted">
                  Click &ldquo;Generate Multi-LODs&rdquo; to build textured 100%, 50%, 25%, and 10% QEM levels with Hausdorff error bounds.
                </div>
              )}
            </>
          )}

          {tab === 'materials' && (
            <>
              <div className="engine-row-between">
                <div>
                  <div className="small"><b>Physically Calibrated PBR Presets &amp; Khronos Extensions</b></div>
                  <div className="small muted">
                    Re-bakes 1024px Albedo/Normal/Roughness/Metalness textures into live .glb/.gltf and compiles KHR extensions.
                  </div>
                </div>
                {appliedPreset && <span className="badge badge--ok mono">Active: {appliedPreset}</span>}
              </div>

              <div className="engine-presets-grid">
                {presets.map((p) => {
                  const rgb = `rgb(${p.base_color_rgb.join(',')})`;
                  const isBusy = busyAction === `preset:${p.id}`;
                  const isApplied = appliedPreset === p.id;
                  return (
                    <div key={p.id} className="engine-preset-card">
                      <div className="engine-preset-head">
                        <span className="engine-swatch" style={{ background: rgb }} />
                        <div>
                          <div className="small"><b>{p.name}</b></div>
                          <div className="small muted">{p.description}</div>
                          <div className="mono small muted" style={{ marginTop: 4 }}>
                            Roughness {p.roughness} · Metalness {p.metalness} · Clearcoat {p.clearcoat}
                          </div>
                        </div>
                      </div>
                      <button
                        type="button"
                        onClick={() => handleApplyPreset(p.id)}
                        disabled={!!busyAction}
                        className={`btn btn--sm ${isApplied ? 'btn--primary' : ''}`}
                      >
                        <Palette className="w-3.5 h-3.5" />
                        <span>{isBusy ? 'Baking 1024px GLB...' : isApplied ? 'Re-Apply Finish' : 'Apply & Re-Bake GLB'}</span>
                      </button>
                    </div>
                  );
                })}
              </div>

              {khrExtensions && Object.keys(khrExtensions).length > 0 && (
                <div className="engine-panel-box small mono muted">
                  Compiled glTF Extensions: {Object.keys(khrExtensions).join(' · ')}
                </div>
              )}
            </>
          )}

          {tab === 'exports' && (
            <div className="engine-exports-grid">
              <div className="engine-export-card">
                <div>
                  <div className="engine-actions-row small">
                    <PackageCheck className="w-4 h-4 text-indigo-400" />
                    <b>Unreal Engine 5 Package</b>
                  </div>
                  <p className="small muted" style={{ marginTop: 6 }}>
                    ZIP with SM_* mesh, LOD1–LOD3, UCX_*_01.obj collider, T_*_D/N/R/M.png, and UnrealAssetManifest.json.
                  </p>
                </div>
                <div className="engine-actions-row">
                  <button
                    type="button"
                    onClick={() => handleBuildGameEngineExport('unreal')}
                    disabled={!!busyAction}
                    className="btn btn--sm btn--primary"
                  >
                    <span>{busyAction === 'export:unreal' ? 'Packaging UE5...' : 'Build UE5 ZIP'}</span>
                  </button>
                  {ue5Info && (
                    <a
                      href={`${apiBase}${ue5Info.download_url}`}
                      download={ue5Info.package_filename}
                      className="btn btn--sm"
                    >
                      <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400" />
                      <span>Download UE5 ({ue5Info.file_count} files)</span>
                    </a>
                  )}
                </div>
              </div>

              <div className="engine-export-card">
                <div>
                  <div className="engine-actions-row small">
                    <PackageCheck className="w-4 h-4 text-sky-400" />
                    <b>Unity URP / HDRP Prefab</b>
                  </div>
                  <p className="small muted" style={{ marginTop: 6 }}>
                    ZIP with GLB mesh, LOD1–LOD3, channel-packed MetallicSmoothness.png (R=M, A=1-R), and Prefab manifest.
                  </p>
                </div>
                <div className="engine-actions-row">
                  <button
                    type="button"
                    onClick={() => handleBuildGameEngineExport('unity')}
                    disabled={!!busyAction}
                    className="btn btn--sm btn--primary"
                  >
                    <span>{busyAction === 'export:unity' ? 'Packaging Unity...' : 'Build Unity ZIP'}</span>
                  </button>
                  {unityInfo && (
                    <a
                      href={`${apiBase}${unityInfo.download_url}`}
                      download={unityInfo.package_filename}
                      className="btn btn--sm"
                    >
                      <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400" />
                      <span>Download Unity ({unityInfo.file_count} files)</span>
                    </a>
                  )}
                </div>
              </div>

              <div className="engine-export-card">
                <div>
                  <div className="engine-actions-row small">
                    <PackageCheck className="w-4 h-4 text-emerald-400" />
                    <b>Apple AR QuickLook (.USDZ)</b>
                  </div>
                  <p className="small muted" style={{ marginTop: 6 }}>
                    Zero-compression USDZ container with Y-up UsdPreviewSurface shader sampled from the asset PBR maps.
                  </p>
                </div>
                <div className="engine-actions-row">
                  <button
                    type="button"
                    onClick={handleBuildUsdz}
                    disabled={!!busyAction}
                    className="btn btn--sm btn--primary"
                  >
                    <span>{busyAction === 'export:usdz' ? 'Compiling USDZ...' : 'Build .USDZ'}</span>
                  </button>
                  {usdzInfo && (
                    <a
                      href={`${apiBase}${usdzInfo.download_url}`}
                      download={`${model.model_id}.usdz`}
                      className="btn btn--sm"
                    >
                      <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400" />
                      <span>Download USDZ ({Math.round(usdzInfo.file_size_bytes / 1024)} KB)</span>
                    </a>
                  )}
                </div>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

export default EnginePipelineModal;
