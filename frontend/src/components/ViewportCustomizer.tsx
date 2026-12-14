import { Sliders, Eye, Sun, X } from 'lucide-react';
import type { ViewportSettings } from '../types';

interface ViewportCustomizerProps {
  isOpen: boolean;
  onClose: () => void;
  settings: ViewportSettings;
  setSettings: React.Dispatch<React.SetStateAction<ViewportSettings>>;
}

const CLAY_COLORS = [
  { label: 'Slate', color: '#cbd5e1' },
  { label: 'Studio White', color: '#f8fafc' },
  { label: 'Terracotta', color: '#ea580c' },
  { label: 'Charcoal', color: '#334155' }
];

const WIREFRAME_COLORS = [
  { label: 'Indigo', color: '#8fa2ff' },
  { label: 'Cyan', color: '#38bdf8' },
  { label: 'Amber', color: '#f59e0b' },
  { label: 'Chalk', color: '#ffffff' }
];

export function ViewportCustomizer({
  isOpen,
  onClose,
  settings,
  setSettings
}: ViewportCustomizerProps) {
  if (!isOpen) return null;

  return (
    <div className="customizer-panel">
      <div className="customizer-header">
        <div className="flex items-center gap-2">
          <Sliders className="w-4 h-4 text-[#8fa2ff]" />
          <span className="customizer-title">Materials & Shading</span>
        </div>
        <button
          onClick={onClose}
          type="button"
          className="customizer-close-btn"
          title="Close Materials"
        >
          <X className="w-3.5 h-3.5" />
        </button>
      </div>

      <div className="customizer-content">
        <div className="customizer-section">
          <label className="section-label">Stage Toggles</label>
          <div className="toggle-row">
            <button
              type="button"
              onClick={() =>
                setSettings((prev) => ({ ...prev, showGrid: !prev.showGrid }))
              }
              className={`toggle-chip ${settings.showGrid ? 'active' : ''}`}
            >
              <Eye className="w-3.5 h-3.5" />
              <span>Grid: {settings.showGrid ? 'ON' : 'OFF'}</span>
            </button>

            <button
              type="button"
              onClick={() =>
                setSettings((prev) => ({ ...prev, showShadows: !prev.showShadows }))
              }
              className={`toggle-chip ${settings.showShadows ? 'active' : ''}`}
            >
              <Sun className="w-3.5 h-3.5" />
              <span>Shadows: {settings.showShadows ? 'ON' : 'OFF'}</span>
            </button>
          </div>
        </div>

        <div className="customizer-section">
          <label className="section-label">Clay Shading Tone</label>
          <div className="color-swatch-row">
            {CLAY_COLORS.map((c) => (
              <button
                key={c.color}
                type="button"
                onClick={() =>
                  setSettings((prev) => ({ ...prev, clayColor: c.color }))
                }
                className={`color-swatch ${
                  settings.clayColor === c.color ? 'active' : ''
                }`}
                style={{ backgroundColor: c.color }}
                title={c.label}
              />
            ))}
            <span className="swatch-label">
              {CLAY_COLORS.find((c) => c.color === settings.clayColor)?.label || 'Custom'}
            </span>
          </div>
        </div>

        <div className="customizer-section">
          <label className="section-label">Wireframe Overlay Color</label>
          <div className="color-swatch-row">
            {WIREFRAME_COLORS.map((c) => (
              <button
                key={c.color}
                type="button"
                onClick={() =>
                  setSettings((prev) => ({ ...prev, wireframeColor: c.color }))
                }
                className={`color-swatch ${
                  settings.wireframeColor === c.color ? 'active' : ''
                }`}
                style={{ backgroundColor: c.color }}
                title={c.label}
              />
            ))}
            <span className="swatch-label">
              {WIREFRAME_COLORS.find((c) => c.color === settings.wireframeColor)?.label || 'Custom'}
            </span>
          </div>
        </div>

        <div className="customizer-section">
          <div className="slider-header">
            <span className="section-label">Surface Roughness</span>
            <span className="slider-val">
              {Math.round(settings.roughnessMultiplier * 100)}%
            </span>
          </div>
          <input
            type="range"
            min={10}
            max={150}
            step={5}
            value={Math.round(settings.roughnessMultiplier * 100)}
            onChange={(e) =>
              setSettings((prev) => ({
                ...prev,
                roughnessMultiplier: Number(e.target.value) / 100
              }))
            }
            className="clean-range-input w-full"
          />
        </div>

        <div className="customizer-section">
          <div className="slider-header">
            <span className="section-label">Surface Metalness</span>
            <span className="slider-val">
              {Math.round(settings.metalnessMultiplier * 100)}%
            </span>
          </div>
          <input
            type="range"
            min={0}
            max={150}
            step={5}
            value={Math.round(settings.metalnessMultiplier * 100)}
            onChange={(e) =>
              setSettings((prev) => ({
                ...prev,
                metalnessMultiplier: Number(e.target.value) / 100
              }))
            }
            className="clean-range-input w-full"
          />
        </div>
      </div>
    </div>
  );
}
