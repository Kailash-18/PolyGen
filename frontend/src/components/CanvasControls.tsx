import { useState } from 'react';
import {
  RotateCw,
  Sun,
  Layers,
  Sliders,
  Camera,
  ChevronDown
} from 'lucide-react';
import type { RenderMode, CameraPreset } from '../types';

interface CanvasControlsProps {
  renderMode: RenderMode;
  setRenderMode: (m: RenderMode) => void;
  autoRotate: boolean;
  setAutoRotate: (r: boolean | ((prev: boolean) => boolean)) => void;
  lightIntensity: number;
  setLightIntensity: (i: number) => void;
  hasTextures: boolean;
  onOpenTextures: () => void;
  explodeProgress: number;
  setExplodeProgress: (p: number) => void;
  onOpenBom: () => void;
  onToggleCustomizer: () => void;
  isCustomizerOpen: boolean;
  onCaptureSnapshot: () => void;
  cameraPreset?: CameraPreset;
  setCameraPreset?: (p: CameraPreset) => void;
}

export function CanvasControls({
  renderMode,
  setRenderMode,
  autoRotate,
  setAutoRotate,
  lightIntensity,
  setLightIntensity,
  explodeProgress,
  setExplodeProgress,
  onCaptureSnapshot,
  cameraPreset = 'default',
  setCameraPreset
}: CanvasControlsProps) {
  const [showSettings, setShowSettings] = useState(false);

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

        <div className="board-filter-tabs">
          {(['pbr', 'shaded', 'wireframe'] as RenderMode[]).map((mode) => (
            <button
              key={mode}
              type="button"
              onClick={() => setRenderMode(mode)}
              className={`board-filter-tab ${renderMode === mode ? 'is-on' : ''}`}
            >
              {mode === 'pbr' ? 'PBR' : mode === 'shaded' ? 'Clay' : 'Wire'}
            </button>
          ))}
        </div>

        <div className="studio-explode-group" title="Explode Assembly">
          <Layers className="w-3.5 h-3.5 muted" />
          <span className="small muted hidden md:inline">Explode</span>
          <input
            type="range"
            min={0}
            max={100}
            step={1}
            value={Math.round(explodeProgress * 100)}
            onChange={(e) => setExplodeProgress(Number(e.target.value) / 100)}
            className="hud-slider-input"
          />
          <span className="mono small num w-8 text-right">{Math.round(explodeProgress * 100)}%</span>
        </div>
      </div>

      <div className="row">
        <button
          type="button"
          onClick={onCaptureSnapshot}
          className="btn btn--sm"
          title="Save Viewport Snapshot"
        >
          <Camera className="w-3.5 h-3.5" />
          <span>Snapshot</span>
        </button>

        <div className="relative">
          <button
            type="button"
            onClick={() => setShowSettings((prev) => !prev)}
            className={`btn btn--sm ${showSettings ? 'btn--primary' : ''}`}
            title="Camera Angles & Lighting"
          >
            <Sliders className="w-3.5 h-3.5" />
            <span>Camera</span>
            <ChevronDown className="w-3 h-3 opacity-60" />
          </button>

          {showSettings && (
            <>
              <div className="fixed inset-0 z-40" onClick={() => setShowSettings(false)} />
              <div className="hud-settings-dropdown studio-camera-popover">
                <div className="label">Camera Angles</div>
                <div className="grid grid-cols-2 gap-1.5 mb-3">
                  {(['isometric', 'front', 'side', 'top'] as CameraPreset[]).map((p) => (
                    <button
                      key={p}
                      type="button"
                      onClick={() => {
                        setCameraPreset && setCameraPreset(p);
                        setShowSettings(false);
                      }}
                      className={`hud-dropdown-btn ${cameraPreset === p ? 'active' : ''}`}
                    >
                      {p.toUpperCase()}
                    </button>
                  ))}
                </div>

                <div className="hud-dropdown-divider" />

                <div className="flex items-center justify-between text-[11px] font-medium mb-1.5 mt-2">
                  <div className="flex items-center gap-1.5">
                    <Sun className="w-3.5 h-3.5 muted" />
                    <span>Light</span>
                  </div>
                  <span className="mono">{lightIntensity.toFixed(1)}x</span>
                </div>
                <input
                  type="range"
                  min={0.2}
                  max={2.5}
                  step={0.1}
                  value={lightIntensity}
                  onChange={(e) => setLightIntensity(Number(e.target.value))}
                  className="hud-slider-input w-full"
                />
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  );
}

export default CanvasControls;
