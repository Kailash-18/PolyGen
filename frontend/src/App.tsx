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
import { BomDrawer } from './components/BomDrawer';
import { ViewportCustomizer } from './components/ViewportCustomizer';
import { SampleModal, type SampleItem } from './components/SampleModal';
import { InteractiveBackground } from './components/InteractiveBackground';
import type { ModelMetadata, ProgressUpdate, ActiveTab, RenderMode, CameraPreset, ViewportSettings } from './types';

const API_BASE = typeof window !== 'undefined'
  ? `${window.location.protocol}//${window.location.hostname}:8000`
  : 'http://localhost:8000';
const WS_BASE = typeof window !== 'undefined'
  ? `${window.location.protocol === 'https:' ? 'wss:' : 'ws:'}//${window.location.hostname}:8000`
  : 'ws://localhost:8000';

function AuthenticatedStudio() {
  const [activeTab, setActiveTab] = useState<ActiveTab>('studio');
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
  const [explodeProgress, setExplodeProgress] = useState(0);

  // Custom Studio Features
  const [viewportSettings, setViewportSettings] = useState<ViewportSettings>({
    showGrid: false,
    showShadows: true,
    clayColor: '#cbd5e1',
    wireframeColor: '#38bdf8',
    roughnessMultiplier: 1.0,
    metalnessMultiplier: 1.0
  });
  const [cameraPreset, setCameraPreset] = useState<CameraPreset>('default');
  const [resetTrigger, setResetTrigger] = useState(0);
  const [isCustomizerOpen, setIsCustomizerOpen] = useState(false);

  // Modals / Drawers
  const [textureModalModel, setTextureModalModel] = useState<ModelMetadata | null>(null);
  const [bomModalModelId, setBomModalModelId] = useState<string | null>(null);
  const [isSampleModalOpen, setIsSampleModalOpen] = useState(false);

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
    const activeText = (customPrompt !== undefined ? customPrompt : prompt).trim();
    const activeStyle = customStyle !== undefined ? customStyle : stylePreset;
    const activeFaces = customFaces !== undefined ? customFaces : targetFaces;
    if (!activeText || isLoading) return;

    setIsLoading(true);
    setProgressData({
      step: 1,
      total_steps: 5,
      stage: 'Connecting',
      progress: 5,
      message: 'Connecting to PolyGen Multi-Stage AI Pipeline...'
    });

    try {
      const ws = new WebSocket(`${WS_BASE}/ws/generate`);

      ws.onopen = () => {
        ws.send(JSON.stringify({
          prompt: `${activeText} (${activeStyle})${negativePrompt.trim() ? ` [Negative: ${negativePrompt.trim()}]` : ''}`,
          target_faces: activeFaces,
          detail_level: 'high'
        }));
      };

      ws.onmessage = (event) => {
        const data = JSON.parse(event.data);
        if (data.error) {
          alert(`Generation error: ${data.error}`);
          setIsLoading(false);
          ws.close();
          return;
        }

        setProgressData(data);

        if (data.progress === 100 && data.result) {
          setActiveModel(data.result);
          setModelsList((prev) => [data.result, ...prev]);
          setIsLoading(false);
          ws.close();
          setTimeout(() => {
            setProgressData(null);
          }, 2500);
        }
      };

      ws.onerror = (err) => {
        console.error('WebSocket connection error, falling back to HTTP:', err);
        fallbackHttpGenerate();
      };
    } catch {
      fallbackHttpGenerate();
    }
  };

  const fallbackHttpGenerate = async () => {
    try {
      setProgressData({
        step: 2,
        total_steps: 5,
        stage: 'Generating',
        progress: 40,
        message: 'Synthesizing 3D geometry & PBR texture maps...'
      });

      const res = await fetch(`${API_BASE}/api/generate`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          prompt: `${prompt.trim()} (${stylePreset})${negativePrompt.trim() ? ` [Negative: ${negativePrompt.trim()}]` : ''}`,
          target_faces: targetFaces,
          detail_level: 'high'
        })
      });

      if (!res.ok) throw new Error('API request failed');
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
      alert(`Generation failed: ${err.message}`);
    } finally {
      setIsLoading(false);
    }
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

  const currentGlbUrl = activeModel ? `${API_BASE}${activeModel.urls.glb}` : null;
  const hasTextures = !!(activeModel?.textures && Object.keys(activeModel.textures).length > 0);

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
                    {activeModel.urls?.glb && (
                      <a
                        href={`${API_BASE}${activeModel.urls.glb}`}
                        download={`polygen_${activeModel.model_id}.glb`}
                        className="btn btn--sm"
                      >
                        Export GLB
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
                lightIntensity={lightIntensity}
                setLightIntensity={setLightIntensity}
                hasTextures={hasTextures}
                onOpenTextures={() => setTextureModalModel(activeModel)}
                explodeProgress={explodeProgress}
                setExplodeProgress={setExplodeProgress}
                onOpenBom={() => {
                  if (activeModel) setBomModalModelId(activeModel.model_id);
                }}
                onToggleCustomizer={() => setIsCustomizerOpen((prev) => !prev)}
                isCustomizerOpen={isCustomizerOpen}
                onCaptureSnapshot={handleCaptureSnapshot}
                cameraPreset={cameraPreset}
                setCameraPreset={setCameraPreset}
              />

              <div className="studio-canvas-frame">
                <Scene3D
                  modelUrl={currentGlbUrl}
                  renderMode={renderMode}
                  autoRotate={autoRotate}
                  lightIntensity={lightIntensity}
                  explodeProgress={explodeProgress}
                  settings={viewportSettings}
                  cameraPreset={cameraPreset}
                  resetTrigger={resetTrigger}
                />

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
                  cameraPreset={cameraPreset}
                  setCameraPreset={setCameraPreset}
                  onResetCamera={() => {
                    setCameraPreset('default');
                    setResetTrigger((prev) => prev + 1);
                  }}
                />

                <ProgressBar progressData={progressData} />
              </div>

              <PromptBar
                prompt={prompt}
                setPrompt={setPrompt}
                targetFaces={targetFaces}
                setTargetFaces={setTargetFaces}
                stylePreset={stylePreset}
                setStylePreset={setStylePreset}
                onGenerate={handleGenerate}
                isLoading={isLoading}
                onOpenSamples={() => setIsSampleModalOpen(true)}
                negativePrompt={negativePrompt}
                setNegativePrompt={setNegativePrompt}
              />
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

      {bomModalModelId && (
        <BomDrawer
          modelId={bomModalModelId}
          apiBase={API_BASE}
          onClose={() => setBomModalModelId(null)}
        />
      )}
    </div>
  );
}

function RootApp() {
  const { isLoggedIn, user } = useAuth();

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
