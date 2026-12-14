import { useState } from 'react';
import {
  RotateCw,
  Sun,
  Sliders,
  Camera,
  ChevronDown,
  Sparkles,
  Box,
  Grid3x3,
  RotateCcw,
  Shield,
  Cpu
} from 'lucide-react';
import type { RenderMode, CameraPreset, HdriPreset } from '../types';

interface CanvasControlsProps {
  renderMode: RenderMode;
  setRenderMode: (m: RenderMode) => void;
  autoRotate: boolean;
  setAutoRotate: (r: boolean | ((prev: boolean) => boolean)) => void;
  turntableSpeed: number;
  setTurntableSpeed: (s: number) => void;
  lightIntensity: number;
  setLightIntensity: (i: number) => void;
  showGrid: boolean;
  onToggleGrid: () => void;
  showBounds: boolean;
  onToggleBounds: () => void;
  showCollider?: boolean;
  onToggleCollider?: () => void;
  onToggleCustomizer: () => void;
  isCustomizerOpen: boolean;
  onCaptureSnapshot: () => void;
  onResetCamera: () => void;
  onOpenEngine?: () => void;
  hasModel?: boolean;
  cameraPreset?: CameraPreset;
  setCameraPreset?: (p: CameraPreset) => void;
  hdriPreset?: HdriPreset;
  setHdriPreset?: (h: HdriPreset) => void;
  envIntensity?: number;
  setEnvIntensity?: (v: number) => void;
}

const HDRI_OPTIONS: { id: HdriPreset; label: string }[] = [
  { id: 'studio', label: 'Studio' },
  { id: 'industrial', label: 'Industrial' },
  { id: 'sunset', label: 'Sunset' },
  { id: 'night', label: 'Night' }
];

const RENDER_MODES: { id: RenderMode; label: string }[] = [
  { id: 'pbr', label: 'PBR' },
  { id: 'overlay', label: 'PBR+Wire' },
  { id: 'shaded', label: 'Clay' },
  { id: 'wireframe', label: 'Wire' }
];

const SPEEDS = [0.5, 1, 2];

export function CanvasControls({
  renderMode,
  setRenderMode,
  autoRotate,
  setAutoRotate,
  turntableSpeed,
  setTurntableSpeed,
  lightIntensity,
  setLightIntensity,
  showGrid,
  onToggleGrid,
  showBounds,
  onToggleBounds,
  showCollider = false,
  onToggleCollider,
  onToggleCustomizer,
  isCustomizerOpen,
  onCaptureSnapshot,
  onResetCamera,
  onOpenEngine,
  hasModel = false,
  cameraPreset = 'default',
  setCameraPreset,
  hdriPreset = 'studio',
  setHdriPreset,
  envIntensity = 0.85,
  setEnvIntensity
}: CanvasControlsProps) {
  const [showSettings, setShowSettings] = useState(false);

  const cycleSpeed = () => {
    const idx = SPEEDS.indexOf(turntableSpeed);
    setTurntableSpeed(SPEEDS[(idx + 1) % SPEEDS.length]);
  };

  return (
    <div className="studio-toolbar">
      <div className="row">
        <button
          type="button"
          onClick={() => setAutoRotate((prev) => !prev)}
          className={`btn btn--sm ${autoRotate ? 'btn--primary' : ''}`}
          title="Toggle Turntable Rotation"
        >
          <RotateCw className={`w-3.5 h-3.5 ${autoRotate ? 'animate-spin-slow' : ''}`} />
          <span>Turntable</span>
        </button>

        {autoRotate && (
          <button
            type="button"
            onClick={cycleSpeed}
            className="btn btn--sm mono"
            title="Cycle Turntable Speed"
          >
            {turntableSpeed}x
          </button>
        )}

        <div className="board-filter-tabs">
          {RENDER_MODES.map((m) => (
            <button
              key={m.id}
              type="button"
              onClick={() => setRenderMode(m.id)}
              className={`board-filter-tab ${renderMode === m.id ? 'is-on' : ''}`}
            >
              {m.label}
            </button>
          ))}
        </div>

        <button
          type="button"
          onClick={onToggleGrid}
          className={`btn btn--sm ${showGrid ? 'btn--primary' : ''}`}
          title="Toggle Studio Floor Grid"
        >
          <Grid3x3 className="w-3.5 h-3.5" />
          <span className="hidden md:inline">Grid</span>
        </button>

        <button
          type="button"
          onClick={onToggleBounds}
          className={`btn btn--sm ${showBounds ? 'btn--primary' : ''}`}
          title="Toggle 3D Bounding Box & Extents"
        >
          <Box className="w-3.5 h-3.5" />
          <span className="hidden md:inline">Bounds</span>
        </button>

        {onToggleCollider && (
          <button
            type="button"
            onClick={onToggleCollider}
            disabled={!hasModel}
            className={`btn btn--sm ${showCollider ? 'btn--primary' : ''}`}
            title="Toggle UCX Physics Convex Hull Collider"
          >
            <Shield className="w-3.5 h-3.5" />
            <span className="hidden md:inline">Collider</span>
          </button>
        )}
      </div>

      <div className="row">
        <button
          type="button"
          onClick={onResetCamera}
          className="btn btn--sm"
          title="Reset Camera View"
        >
          <RotateCcw className="w-3.5 h-3.5" />
          <span className="hidden lg:inline">Reset</span>
        </button>

        <button
          type="button"
          onClick={onCaptureSnapshot}
          className="btn btn--sm"
          title="Capture Viewport PNG Snapshot"
        >
          <Camera className="w-3.5 h-3.5" />
          <span>Snapshot</span>
        </button>

        <button
          type="button"
          onClick={onToggleCustomizer}
          className={`btn btn--sm ${isCustomizerOpen ? 'btn--primary' : ''}`}
          title="Material & Shading Tuning"
        >
          <Sparkles className="w-3.5 h-3.5" />
          <span className="hidden lg:inline">Materials</span>
        </button>

        {onOpenEngine && (
          <button
            type="button"
            onClick={onOpenEngine}
            disabled={!hasModel}
            className="btn btn--sm"
            title="Engine & Physics Pipeline (LODs, Colliders, USDZ, UE5/Unity)"
          >
            <Cpu className="w-3.5 h-3.5" />
            <span>Engine</span>
          </button>
        )}

        <div className="relative">
          <button
            type="button"
            onClick={() => setShowSettings((prev) => !prev)}
            className={`btn btn--sm ${showSettings ? 'btn--primary' : ''}`}
            title="Camera Angles & HDRI Lighting"
          >
            <Sliders className="w-3.5 h-3.5" />
            <span>HDRI & Cam</span>
            <ChevronDown className="w-3 h-3 opacity-60" />
          </button>

          {showSettings && (
            <>
              <div className="fixed inset-0 z-40" onClick={() => setShowSettings(false)} />
              <div className="hud-settings-dropdown studio-camera-popover">
                <div className="label">HDRI Environment</div>
                <div className="grid grid-cols-2 gap-1.5 mb-3">
                  {HDRI_OPTIONS.map((h) => (
                    <button
                      key={h.id}
                      type="button"
                      onClick={() => setHdriPreset && setHdriPreset(h.id)}
                      className={`hud-dropdown-btn ${hdriPreset === h.id ? 'active' : ''}`}
                    >
                      {h.label}
                    </button>
                  ))}
                </div>

                <div className="label">Camera Angles</div>
                <div className="grid grid-cols-2 gap-1.5 mb-3">
                  {(['isometric', 'front', 'side', 'top'] as CameraPreset[]).map((p) => (
                    <button
                      key={p}
                      type="button"
                      onClick={() => {
                        if (setCameraPreset) setCameraPreset(p);
                        setShowSettings(false);
                      }}
                      className={`hud-dropdown-btn ${cameraPreset === p ? 'active' : ''}`}
                    >
                      {p.toUpperCase()}
                    </button>
                  ))}
                </div>

                <div className="hud-dropdown-divider" />

                <div className="hud-slider-row" style={{ marginTop: 8 }}>
                  <span className="hud-slider-label">
                    <Sun className="w-3.5 h-3.5 muted" />
                    <span>Light</span>
                  </span>
                  <span className="mono">{lightIntensity.toFixed(1)}x</span>
                </div>
                <input
                  type="range"
                  min={0.2}
                  max={2.2}
                  step={0.05}
                  value={lightIntensity}
                  onChange={(e) => setLightIntensity(Number(e.target.value))}
                  className="hud-slider-input w-full mb-2"
                />

                {setEnvIntensity && (
                  <>
                    <div className="hud-slider-row">
                      <span>HDRI Reflection</span>
                      <span className="mono">{envIntensity.toFixed(2)}</span>
                    </div>
                    <input
                      type="range"
                      min={0.1}
                      max={2.0}
                      step={0.05}
                      value={envIntensity}
                      onChange={(e) => setEnvIntensity(Number(e.target.value))}
                      className="hud-slider-input w-full"
                    />
                  </>
                )}
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  );
}

export default CanvasControls;
