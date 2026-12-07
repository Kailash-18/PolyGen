import React, { useState } from 'react';
import { Layers, ArrowUp, SlidersHorizontal, ChevronDown, ChevronUp } from 'lucide-react';

interface PromptBarProps {
  prompt: string;
  setPrompt: (p: string) => void;
  targetFaces: number;
  setTargetFaces: (f: number) => void;
  stylePreset: string;
  setStylePreset: (s: string) => void;
  onGenerate: () => void;
  isLoading: boolean;
  onOpenSamples: () => void;
  negativePrompt?: string;
  setNegativePrompt?: (np: string) => void;
}

const STYLES = ['Realistic PBR', 'Sci-Fi Cyber', 'Stylized Fantasy', 'Antique Bronze', 'Low Poly CAD'];
const POLY_PRESETS = [5000, 10000, 25000];

export function PromptBar({
  prompt,
  setPrompt,
  targetFaces,
  setTargetFaces,
  stylePreset,
  setStylePreset,
  onGenerate,
  isLoading,
  onOpenSamples,
  negativePrompt = 'blurry, distorted, holes, non-manifold, low quality',
  setNegativePrompt
}: PromptBarProps) {
  const [showAdvanced, setShowAdvanced] = useState(false);

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      if (!isLoading && prompt.trim()) {
        onGenerate();
      }
    }
  };

  return (
    <div className="studio-prompt-footer">
      {showAdvanced && (
        <div className="studio-negative-row">
          <span className="mono small muted">Negative:</span>
          <input
            type="text"
            value={negativePrompt}
            onChange={(e) => setNegativePrompt && setNegativePrompt(e.target.value)}
            placeholder="Features to avoid (e.g. 'blurry, holes, distorted')..."
            className="advanced-negative-input"
          />
        </div>
      )}

      <div className="studio-prompt-row">
        <button
          type="button"
          onClick={onOpenSamples}
          className="btn btn--sm"
          title="Browse Sample Prompts"
        >
          <Layers className="w-3.5 h-3.5" />
          <span className="hidden md:inline">Samples</span>
        </button>

        <input
          type="text"
          value={prompt}
          onChange={(e) => setPrompt(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder="Describe a 3D model to generate..."
          className="prompt-main-input"
          disabled={isLoading}
        />

        <button
          type="button"
          onClick={() => setShowAdvanced((prev) => !prev)}
          className={`btn btn--sm ${showAdvanced ? 'btn--primary' : ''}`}
          title="Negative Prompt Options"
        >
          <SlidersHorizontal className="w-3.5 h-3.5" />
          {showAdvanced ? <ChevronDown className="w-3 h-3" /> : <ChevronUp className="w-3 h-3" />}
        </button>

        <select
          value={stylePreset}
          onChange={(e) => setStylePreset(e.target.value)}
          disabled={isLoading}
          className="dock-select-chip"
          title="Material Style"
        >
          {STYLES.map((s) => (
            <option key={s} value={s}>{s}</option>
          ))}
        </select>

        <select
          value={targetFaces}
          onChange={(e) => setTargetFaces(Number(e.target.value))}
          disabled={isLoading}
          className="dock-select-chip mono"
          title="Target Polygon Count"
        >
          {POLY_PRESETS.map((n) => (
            <option key={n} value={n}>{(n / 1000)}k tris</option>
          ))}
        </select>

        <button
          type="button"
          onClick={onGenerate}
          disabled={isLoading || !prompt.trim()}
          className="btn btn--primary"
          title="Generate 3D Model (Enter)"
        >
          {isLoading ? (
            <div className="dock-btn-spinner" />
          ) : (
            <>
              <span>Generate</span>
              <ArrowUp className="w-3.5 h-3.5" />
            </>
          )}
        </button>
      </div>
    </div>
  );
}

export default PromptBar;
