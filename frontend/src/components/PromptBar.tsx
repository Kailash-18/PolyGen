import React, { useState } from 'react';
import { Layers, ArrowUp, SlidersHorizontal, ChevronDown, ChevronUp, KeyRound, Sparkles, Wand2 } from 'lucide-react';

interface PromptBarProps {
  prompt: string;
  setPrompt: (p: string) => void;
  enhancedPrompt?: string;
  setEnhancedPrompt?: (p: string) => void;
  onEnhancePrompt?: () => void;
  onGenerateEnhanced?: () => void;
  isEnhancing?: boolean;
  targetFaces: number;
  setTargetFaces: (f: number) => void;
  stylePreset: string;
  setStylePreset: (s: string) => void;
  onGenerate: () => void;
  isLoading: boolean;
  onOpenSamples: () => void;
  negativePrompt?: string;
  setNegativePrompt?: (np: string) => void;
  geminiApiKey?: string;
  setGeminiApiKey?: (k: string) => void;
}

const STYLES = ['Realistic PBR', 'Sci-Fi Cyber', 'Stylized Fantasy', 'Antique Bronze', 'Low Poly CAD'];
const POLY_PRESETS = [5000, 10000, 25000];

export function PromptBar({
  prompt,
  setPrompt,
  enhancedPrompt = '',
  setEnhancedPrompt,
  onEnhancePrompt,
  onGenerateEnhanced,
  isEnhancing = false,
  targetFaces,
  setTargetFaces,
  stylePreset,
  setStylePreset,
  onGenerate,
  isLoading,
  onOpenSamples,
  negativePrompt = 'blurry, distorted, holes, non-manifold, low quality',
  setNegativePrompt,
  geminiApiKey = '',
  setGeminiApiKey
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
        <div className="flex flex-col gap-2">
          <div className="studio-negative-row">
            <span className="mono small muted shrink-0">Negative:</span>
            <input
              type="text"
              value={negativePrompt}
              onChange={(e) => setNegativePrompt && setNegativePrompt(e.target.value)}
              placeholder="Features to avoid (e.g. 'blurry, holes, distorted')..."
              className="advanced-negative-input"
            />
          </div>

          {setGeminiApiKey && (
            <div className="studio-negative-row">
              <KeyRound className="w-3.5 h-3.5 muted shrink-0" />
              <span className="mono small muted shrink-0">Gemini Key:</span>
              <input
                type="password"
                value={geminiApiKey}
                onChange={(e) => setGeminiApiKey(e.target.value)}
                placeholder="Optional Gemini API key for custom arbitrary 3D shapes..."
                className="advanced-negative-input"
              />
            </div>
          )}
        </div>
      )}

      {onEnhancePrompt && (
        <div className="studio-enhancer-row">
          <span className="enhancer-badge mono shrink-0">
            <Sparkles className="w-3 h-3" />
            <span>Prompt Enhancer</span>
          </span>
          <input
            type="text"
            value={enhancedPrompt}
            onChange={(e) => setEnhancedPrompt && setEnhancedPrompt(e.target.value)}
            placeholder="Enter a short name below (e.g. 'chair', 'bag') and click Enhance for a detailed multi-part 3D spec..."
            className="advanced-negative-input"
            disabled={isLoading || isEnhancing}
          />
          <button
            type="button"
            onClick={onEnhancePrompt}
            disabled={isLoading || isEnhancing || !prompt.trim()}
            className="btn btn--sm shrink-0"
            title="Enhance prompt with AI product details & realistic materials"
          >
            <Wand2 className="w-3.5 h-3.5" />
            <span>{isEnhancing ? 'Enhancing...' : 'Enhance'}</span>
          </button>
          {enhancedPrompt.trim() && onGenerateEnhanced && (
            <button
              type="button"
              onClick={onGenerateEnhanced}
              disabled={isLoading || isEnhancing}
              className="btn btn--sm btn--primary shrink-0"
              title="Generate 3D asset using this enhanced specification"
            >
              <span>Build Enhanced</span>
              <ArrowUp className="w-3 h-3" />
            </button>
          )}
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
          placeholder="Describe any 3D object (e.g. 'wooden house', 'red apple', 'dragon', 'wristwatch', 'robot dog')..."
          className="prompt-main-input"
          disabled={isLoading}
        />

        <button
          type="button"
          onClick={() => setShowAdvanced((prev) => !prev)}
          className={`btn btn--sm ${showAdvanced ? 'btn--primary' : ''}`}
          title="Negative Prompt & Gemini API Key"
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
          title="QEM Target Triangle Count"
        >
          {POLY_PRESETS.map((n) => (
            <option key={n} value={n}>{(n / 1000)}k tris</option>
          ))}
        </select>

        <button
          type="button"
          onClick={() => onGenerate()}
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
