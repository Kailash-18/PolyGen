import { useState, useEffect } from 'react';
import './App.css';
import { ThemeProvider } from './context/ThemeContext';
import { AuthProvider, useAuth } from './context/AuthContext';
import { Navbar } from './components/Navbar';
import { Scene3D } from './canvas/Scene3D';
import { PromptBar } from './components/PromptBar';
import { ProgressBar } from './components/ProgressBar';
import { StatsCard } from './components/StatsCard';
import { CanvasControls } from './components/CanvasControls';
import { LibraryView } from './components/LibraryView';
import { AuditView } from './components/AuditView';
import { ExploreView } from './components/ExploreView';
import { LoginDashboard } from './components/LoginDashboard';
import { TexturePreviewModal } from './components/TexturePreviewModal';
import { EnginePipelineModal } from './components/EnginePipelineModal';
import { ViewportCustomizer } from './components/ViewportCustomizer';
import { SampleModal, type SampleItem } from './components/SampleModal';
import { InteractiveBackground } from './components/InteractiveBackground';
import { ErrorBoundary } from './components/ErrorBoundary';
import { API_BASE, WS_BASE } from './utils/api';
import type { ModelMetadata, ProgressUpdate, ActiveTab, RenderMode, CameraPreset, ViewportSettings } from './types';

const TAB_ROUTES: Record<ActiveTab, string> = {
  studio: '/studio',
  explore: '/samples',
  library: '/library',
  audit: '/telemetry'
};

function getInitialTabFromPath(): ActiveTab {
  try {
    const p = window.location.pathname.toLowerCase();
    if (p.includes('sample') || p.includes('explore')) return 'explore';
    if (p.includes('library')) return 'library';
    if (p.includes('telemetry') || p.includes('audit')) return 'audit';
  } catch {
    // ignore URL errors
  }
  return 'studio';
}

function AuthenticatedStudio() {
  const [activeTab, setActiveTab] = useState<ActiveTab>(getInitialTabFromPath);
  const [prompt, setPrompt] = useState('A rusted medieval broadsword with a glowing blue sapphire in the hilt');
  const [negativePrompt, setNegativePrompt] = useState('blurry, distorted, holes, non-manifold, low quality');
  const [targetFaces, setTargetFaces] = useState(10000);
  const [stylePreset, setStylePreset] = useState('Realistic PBR');
  const [isLoading, setIsLoading] = useState(false);
  const [progressData, setProgressData] = useState<ProgressUpdate | null>(null);
  const [activeModel, setActiveModel] = useState<ModelMetadata | null>(null);
  const [modelsList, setModelsList] = useState<ModelMetadata[]>([]);
  const [gpuInfo, setGpuInfo] = useState<{ cuda_available: boolean; device_name: string } | undefined>(undefined);

  // 3D Viewport Controls & Customization
  const [renderMode, setRenderMode] = useState<RenderMode>('pbr');
  const [autoRotate, setAutoRotate] = useState(false);
  const [lightIntensity, setLightIntensity] = useState(0.75);
  const [enhancedPrompt, setEnhancedPrompt] = useState('');
  const [isEnhancing, setIsEnhancing] = useState(false);
  const [geminiApiKey, setGeminiApiKey] = useState(() => {
    try {
      return localStorage.getItem('polygen_gemini_key') || '';
    } catch {
      return '';
    }
  });

  useEffect(() => {
    try {
      const targetPath = TAB_ROUTES[activeTab] || '/studio';
      if (window.location.pathname !== targetPath) {
        window.history.replaceState(null, '', targetPath);
      }
    } catch {
      // ignore history API restriction
    }
  }, [activeTab]);

  useEffect(() => {
    try {
      if (geminiApiKey.trim()) {
        localStorage.setItem('polygen_gemini_key', geminiApiKey.trim());
      } else {
        localStorage.removeItem('polygen_gemini_key');
      }
    } catch {
      // ignore storage failure
    }
  }, [geminiApiKey]);

  // Custom Studio Features
  const [viewportSettings, setViewportSettings] = useState<ViewportSettings>({
    showGrid: false,
    showShadows: true,
    showBounds: false,
    showCollider: false,
    turntableSpeed: 1,
    clayColor: '#cbd5e1',
    wireframeColor: '#8fa2ff',
    roughnessMultiplier: 1.0,
    metalnessMultiplier: 1.0,
    hdriPreset: 'studio',
    envIntensity: 0.85
  });
  const [cameraPreset, setCameraPreset] = useState<CameraPreset>('default');
  const [resetTrigger, setResetTrigger] = useState(0);
  const [isCustomizerOpen, setIsCustomizerOpen] = useState(false);
  const [generateError, setGenerateError] = useState<string | null>(null);

  // Modals & Engine Overlays
  const [textureModalModel, setTextureModalModel] = useState<ModelMetadata | null>(null);
  const [isSampleModalOpen, setIsSampleModalOpen] = useState(false);
  const [isEngineModalOpen, setIsEngineModalOpen] = useState(false);
  const [activeLod, setActiveLod] = useState<string>('LOD0');
  const [activeLodUrl, setActiveLodUrl] = useState<string | null>(null);
  const [colliderUrl, setColliderUrl] = useState<string | null>(null);

  const handleCaptureSnapshot = () => {
    const canvas = document.querySelector('.scene-container canvas') as HTMLCanvasElement;
    if (!canvas) return;
    try {
      const dataUrl = canvas.toDataURL('image/png');
      const a = document.createElement('a');
      a.href = dataUrl;
      a.download = `polygen_${activeModel?.model_id || 'viewport'}_render.png`;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
    } catch (err) {
      console.warn('Could not capture canvas snapshot:', err);
    }
  };

  // Fetch initial health and library models on load (do not auto-load a sample model on startup)
  const loadModels = () => {
    fetch(`${API_BASE}/api/models`)
      .then((res) => res.json())
      .then((data) => {
        if (data.models && Array.isArray(data.models)) {
          setModelsList(data.models);
        }
      })
      .catch((err) => console.warn('Could not load models list:', err));
  };

  useEffect(() => {
    fetch(`${API_BASE}/api/health`)
      .then((res) => res.json())
      .then((data) => {
        if (data.gpu) setGpuInfo(data.gpu);
      })
      .catch((err) => console.warn('Backend not yet reachable on port 8000:', err));

    loadModels();
  }, []);

  const handleGenerate = (
    customPrompt?: string,
    customStyle?: string,
    customFaces?: number
  ) => {
    const activeText = (typeof customPrompt === 'string' ? customPrompt : prompt).trim();
    const activeStyle = typeof customStyle === 'string' ? customStyle : stylePreset;
    const activeFaces = typeof customFaces === 'number' ? customFaces : targetFaces;
    if (!activeText || isLoading) return;

    setGenerateError(null);
    setIsLoading(true);
    setProgressData({
      step: 1,
      total_steps: 5,
      stage: 'Connecting',
      progress: 5,
      message: 'Connecting to PolyGen Multi-Stage AI Pipeline...'
    });

    let finished = false;
    try {
      const ws = new WebSocket(`${WS_BASE}/ws/generate`);

      ws.onopen = () => {
        ws.send(JSON.stringify({
          prompt: `${activeText} (${activeStyle})${negativePrompt.trim() ? ` [Negative: ${negativePrompt.trim()}]` : ''}`,
          target_faces: activeFaces,
          detail_level: 'high',
          gemini_api_key: geminiApiKey.trim()
        }));
      };

      ws.onmessage = (event) => {
        const data = JSON.parse(event.data);
        if (data.error) {
          finished = true;
          setGenerateError(`Generation error: ${data.error}`);
          setIsLoading(false);
          setProgressData(null);
          ws.close();
          return;
        }

        setProgressData(data);

        if (data.progress === 100 && data.result) {
          finished = true;
          setActiveModel(data.result);
          setModelsList((prev) => [data.result, ...prev]);
          setIsLoading(false);
          ws.close();
          setTimeout(() => {
            setProgressData(null);
          }, 2500);
        }
      };

      ws.onerror = () => {
        if (!finished) {
          finished = true;
          fallbackHttpGenerate(activeText, activeStyle, activeFaces);
        }
      };

      ws.onclose = () => {
        if (!finished) {
          finished = true;
          fallbackHttpGenerate(activeText, activeStyle, activeFaces);
        }
      };
    } catch {
      fallbackHttpGenerate(activeText, activeStyle, activeFaces);
    }
  };

  const fallbackHttpGenerate = async (
    activeText: string,
    activeStyle: string,
    activeFaces: number
  ) => {
    try {
      setProgressData({
        step: 2,
        total_steps: 4,
        stage: 'Generating',
        progress: 45,
        message: 'Synthesizing 3D geometry & 1024px PBR texture maps...'
      });

      const res = await fetch(`${API_BASE}/api/generate`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          prompt: `${activeText} (${activeStyle})${negativePrompt.trim() ? ` [Negative: ${negativePrompt.trim()}]` : ''}`,
          target_faces: activeFaces,
          detail_level: 'high',
          gemini_api_key: geminiApiKey.trim()
        })
      });

      if (!res.ok) {
        const errPayload = await res.json().catch(() => ({}));
        throw new Error(errPayload.detail || `Server error (${res.status})`);
      }
      const data: ModelMetadata = await res.json();

      setActiveModel(data);
      setModelsList((prev) => [data, ...prev]);
      setProgressData({
        step: 5,
        total_steps: 5,
        stage: 'Complete',
        progress: 100,
        message: '3D Asset ready with PBR textures!',
        result: data
      });
      setTimeout(() => {
        setProgressData(null);
      }, 2500);
    } catch (err: any) {
      setGenerateError(`Generation failed: ${err?.message || 'Unable to reach generation server'}`);
      setProgressData(null);
    } finally {
      setIsLoading(false);
    }
  };

  const handleEnhancePrompt = async () => {
    const raw = prompt.trim();
    if (!raw || isEnhancing) return;
    setIsEnhancing(true);
    setGenerateError(null);
    try {
      const res = await fetch(`${API_BASE}/api/enhance-prompt`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          prompt: raw,
          style_preset: stylePreset,
          gemini_api_key: geminiApiKey.trim()
        })
      });
      if (!res.ok) {
        const errPayload = await res.json().catch(() => ({}));
        throw new Error(errPayload.detail || `Enhance failed (${res.status})`);
      }
      const data = await res.json();
      if (data.enhanced_prompt) {
        setEnhancedPrompt(data.enhanced_prompt);
      }
    } catch (err: any) {
      setGenerateError(`Prompt enhancer error: ${err?.message || 'Unable to enhance prompt'}`);
    } finally {
      setIsEnhancing(false);
    }
  };

  const handleGenerateEnhanced = () => {
    const spec = enhancedPrompt.trim();
    if (!spec) return;
    setPrompt(spec);
    handleGenerate(spec, stylePreset, targetFaces);
  };

  const handleDeleteModel = async (id: string) => {
    if (!confirm(`Are you sure you want to delete asset ${id}?`)) return;
    try {
      await fetch(`${API_BASE}/api/models/${id}`, { method: 'DELETE' });
      setModelsList((prev) => prev.filter((m) => m.model_id !== id));
      if (activeModel?.model_id === id) {
        setActiveModel(null);
      }
    } catch (err) {
      console.error('Failed to delete model:', err);
    }
  };

  useEffect(() => {
    setActiveLod('LOD0');
    setActiveLodUrl(null);
    setColliderUrl(activeModel?.collider_glb_url || null);
    setViewportSettings((prev) => ({ ...prev, showCollider: false }));
  }, [activeModel?.model_id, activeModel?.collider_glb_url]);

  const handleModelUpdated = (updated: Partial<ModelMetadata>) => {
    setActiveModel((prev) => {
      if (!prev) return prev;
      const merged = { ...prev, ...updated };
      setModelsList((list) => list.map((item) => (item.model_id === prev.model_id ? merged : item)));
      return merged;
    });
  };

  const handleToggleCollider = async () => {
    if (!activeModel) return;
    if (viewportSettings.showCollider) {
      setViewportSettings((prev) => ({ ...prev, showCollider: false }));
      return;
    }
    if (colliderUrl) {
      setViewportSettings((prev) => ({ ...prev, showCollider: true }));
      return;
    }
    try {
      const res = await fetch(`${API_BASE}/api/collision/generate/${activeModel.model_id}`, {
        method: 'POST'
      });
      if (!res.ok) return;
      const data = await res.json();
      if (data.collider_glb_url) {
        setColliderUrl(data.collider_glb_url);
        handleModelUpdated({ collider_glb_url: data.collider_glb_url });
        setViewportSettings((prev) => ({ ...prev, showCollider: true }));
      }
    } catch (err) {
      console.warn('Could not compute collider overlay:', err);
    }
  };

  const currentGlbUrl = activeModel ? `${API_BASE}${activeLodUrl || activeModel.urls.glb}` : null;
  const currentColliderUrl = colliderUrl ? `${API_BASE}${colliderUrl}` : null;

  return (
    <div className="sentinel-shell">
      <Navbar
        activeTab={activeTab}
        setActiveTab={setActiveTab}
        gpuInfo={gpuInfo}
      />

      <main className="sentinel-main-board studio-board-tight">
        {activeTab === 'studio' && (
          <div className="wrap route studio-wrap-wide">
            <div className="studio-head-bar">
              <div className="row">
                <span className="eyebrow">Workspace</span>
                <h1 className="studio-head-title">3D Studio</h1>
              </div>

              <div className="row">
                {activeModel && (
                  <>
                    <span className="badge badge--ok">#{activeModel.model_id.replace(/^week\d+_?/i, '')}</span>
                    {activeLod !== 'LOD0' && activeModel.lods?.[activeLod] && (
                      <button
                        type="button"
                        onClick={() => {
                          setActiveLod('LOD0');
                          setActiveLodUrl(null);
                        }}
                        className="badge"
                        title="Viewing decimated LOD; click to restore LOD0"
                      >
                        {activeLod} ({activeModel.lods[activeLod].face_count.toLocaleString()} tris) ×
                      </button>
                    )}
                    {activeModel.urls?.glb && (
                      <a
                        href={`${API_BASE}${activeModel.urls.glb}`}
                        download={`polygen_${activeModel.model_id}.glb`}
                        className="btn btn--sm"
                      >
                        Export GLB
                      </a>
                    )}
                    {activeModel.urls?.gltf && (
                      <a
                        href={`${API_BASE}${activeModel.urls.gltf}`}
                        download={`polygen_${activeModel.model_id}.gltf`}
                        className="btn btn--sm"
                      >
                        Export GLTF
                      </a>
                    )}
                    {activeModel.urls?.obj && (
                      <a
                        href={`${API_BASE}${activeModel.urls.obj}`}
                        download={`polygen_${activeModel.model_id}.obj`}
                        className="btn btn--sm"
                      >
                        Export OBJ
                      </a>
                    )}
                  </>
                )}
              </div>
            </div>

            <div className="card studio-panel">
              <CanvasControls
                renderMode={renderMode}
                setRenderMode={setRenderMode}
                autoRotate={autoRotate}
                setAutoRotate={setAutoRotate}
                turntableSpeed={viewportSettings.turntableSpeed ?? 1}
                setTurntableSpeed={(s) => setViewportSettings((prev) => ({ ...prev, turntableSpeed: s }))}
                lightIntensity={lightIntensity}
                setLightIntensity={setLightIntensity}
                showGrid={viewportSettings.showGrid}
                onToggleGrid={() => setViewportSettings((prev) => ({ ...prev, showGrid: !prev.showGrid }))}
                showBounds={!!viewportSettings.showBounds}
                onToggleBounds={() => setViewportSettings((prev) => ({ ...prev, showBounds: !prev.showBounds }))}
                showCollider={!!viewportSettings.showCollider}
                onToggleCollider={handleToggleCollider}
                onToggleCustomizer={() => setIsCustomizerOpen((prev) => !prev)}
                isCustomizerOpen={isCustomizerOpen}
                onCaptureSnapshot={handleCaptureSnapshot}
                onResetCamera={() => {
                  setCameraPreset('default');
                  setResetTrigger((prev) => prev + 1);
                }}
                onOpenEngine={() => setIsEngineModalOpen(true)}
                hasModel={!!activeModel}
                cameraPreset={cameraPreset}
                setCameraPreset={setCameraPreset}
                hdriPreset={viewportSettings.hdriPreset || 'studio'}
                setHdriPreset={(h) => setViewportSettings((prev) => ({ ...prev, hdriPreset: h }))}
                envIntensity={viewportSettings.envIntensity ?? 0.85}
                setEnvIntensity={(v) => setViewportSettings((prev) => ({ ...prev, envIntensity: v }))}
              />

              <div className="studio-canvas-frame">
                <ErrorBoundary fallbackTitle="3D viewport encountered a rendering error.">
                  <Scene3D
                    modelUrl={currentGlbUrl}
                    colliderUrl={currentColliderUrl}
                    renderMode={renderMode}
                    autoRotate={autoRotate}
                    lightIntensity={lightIntensity}
                    settings={viewportSettings}
                    cameraPreset={cameraPreset}
                    resetTrigger={resetTrigger}
                  />
                </ErrorBoundary>

                {!activeModel && !isLoading && (
                  <div className="studio-empty-overlay">
                    <p>Describe a 3D model below or pick from Samples.</p>
                    <div className="row">
                      <button type="button" onClick={() => setActiveTab('explore')} className="btn btn--sm glossy-btn">
                        Browse Samples
                      </button>
                    </div>
                  </div>
                )}

                <ViewportCustomizer
                  isOpen={isCustomizerOpen}
                  onClose={() => setIsCustomizerOpen(false)}
                  settings={viewportSettings}
                  setSettings={setViewportSettings}
                />

                <ProgressBar progressData={progressData} />
              </div>

              <PromptBar
                prompt={prompt}
                setPrompt={setPrompt}
                enhancedPrompt={enhancedPrompt}
                setEnhancedPrompt={setEnhancedPrompt}
                onEnhancePrompt={handleEnhancePrompt}
                onGenerateEnhanced={handleGenerateEnhanced}
                isEnhancing={isEnhancing}
                targetFaces={targetFaces}
                setTargetFaces={setTargetFaces}
                stylePreset={stylePreset}
                setStylePreset={setStylePreset}
                onGenerate={handleGenerate}
                isLoading={isLoading}
                onOpenSamples={() => setIsSampleModalOpen(true)}
                negativePrompt={negativePrompt}
                setNegativePrompt={setNegativePrompt}
                geminiApiKey={geminiApiKey}
                setGeminiApiKey={setGeminiApiKey}
              />

              {generateError && (
                <div className="engine-error-banner" style={{ marginTop: 10 }}>
                  <span>{generateError}</span>
                </div>
              )}
            </div>

            <StatsCard
              model={activeModel}
              apiBase={API_BASE}
              onOpenTextures={() => setTextureModalModel(activeModel)}
            />
          </div>
        )}

        {activeTab === 'explore' && (
          <ExploreView
            onSelectPrompt={(selectedPrompt, selectedStyle, selectedFaces) => {
              setPrompt(selectedPrompt);
              setStylePreset(selectedStyle);
              setTargetFaces(selectedFaces);
              setActiveTab('studio');
              handleGenerate(selectedPrompt, selectedStyle, selectedFaces);
            }}
          />
        )}

        {activeTab === 'library' && (
          <LibraryView
            models={modelsList}
            apiBase={API_BASE}
            onSelectModel={(m) => {
              setActiveModel(m);
              setActiveTab('studio');
            }}
            onDeleteModel={handleDeleteModel}
            onOpenTextures={(m) => setTextureModalModel(m)}
            onGoToStudio={() => setActiveTab('studio')}
          />
        )}

        {activeTab === 'audit' && (
          <AuditView models={modelsList} gpuInfo={gpuInfo} />
        )}
      </main>

      {/* 3D Samples Modal Catalog */}
      <SampleModal
        isOpen={isSampleModalOpen}
        onClose={() => setIsSampleModalOpen(false)}
        onSelectSample={(sample: SampleItem) => {
          setPrompt(sample.prompt);
          setStylePreset(sample.style);
          setTargetFaces(sample.faces);
          setIsSampleModalOpen(false);
          handleGenerate(sample.prompt, sample.style, sample.faces);
        }}
      />

      {textureModalModel && textureModalModel.textures && (
        <TexturePreviewModal
          modelId={textureModalModel.model_id}
          textures={textureModalModel.textures}
          apiBase={API_BASE}
          onClose={() => setTextureModalModel(null)}
        />
      )}

      {isEngineModalOpen && activeModel && (
        <EnginePipelineModal
          model={activeModel}
          apiBase={API_BASE}
          activeLod={activeLod}
          showCollider={!!viewportSettings.showCollider}
          onSelectLod={(lodLevel, lodUrl) => {
            setActiveLod(lodLevel);
            setActiveLodUrl(lodUrl);
          }}
          onColliderReady={(url, showNow = true) => {
            setColliderUrl(url);
            handleModelUpdated({ collider_glb_url: url });
            setViewportSettings((prev) => ({ ...prev, showCollider: showNow }));
          }}
          onModelUpdated={handleModelUpdated}
          onClose={() => setIsEngineModalOpen(false)}
        />
      )}
    </div>
  );
}

function RootApp() {
  const { isLoggedIn, user } = useAuth();

  useEffect(() => {
    if (!isLoggedIn || !user) {
      try {
        if (window.location.pathname !== '/login') {
          window.history.replaceState(null, '', '/login');
        }
      } catch {
        // ignore history API restriction
      }
    }
  }, [isLoggedIn, user]);

  if (!isLoggedIn || !user) {
    return <LoginDashboard />;
  }

  return <AuthenticatedStudio />;
}

export function App() {
  return (
    <ThemeProvider>
      <AuthProvider>
        <InteractiveBackground />
        <RootApp />
      </AuthProvider>
    </ThemeProvider>
  );
}

export default App;
