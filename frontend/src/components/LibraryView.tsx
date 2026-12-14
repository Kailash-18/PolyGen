import { useState } from 'react';
import {
  FolderOpen,
  Search,
  Download,
  Trash2,
  Layers,
  ArrowUpRight,
  Plus
} from 'lucide-react';
import type { ModelMetadata } from '../types';

interface LibraryViewProps {
  models: ModelMetadata[];
  apiBase: string;
  onSelectModel: (m: ModelMetadata) => void;
  onDeleteModel: (id: string) => void;
  onOpenTextures: (m: ModelMetadata) => void;
  onGoToStudio: () => void;
}

export function LibraryView({
  models,
  apiBase,
  onSelectModel,
  onDeleteModel,
  onOpenTextures,
  onGoToStudio
}: LibraryViewProps) {
  const [search, setSearch] = useState('');

  const filtered = models.filter((m) =>
    m.prompt.toLowerCase().includes(search.toLowerCase()) ||
    m.model_id.toLowerCase().includes(search.toLowerCase())
  );

  return (
    <div className="wrap route">
      <div className="phead">
        <div>
          <span className="eyebrow">Asset Library</span>
          <h1>Generated Models</h1>
          <p className="lede">
            Inspect meshes, view baked PBR texture maps, and export binary GLB or OBJ files ({models.length} total).
          </p>
        </div>

        <div className="phead__aside board-toolbar">
          <div className="board-search">
            <Search className="w-3.5 h-3.5 muted" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Filter by prompt or ID..."
              className="board-search-input"
            />
          </div>

          <button type="button" onClick={onGoToStudio} className="board-primary-btn">
            <Plus className="w-3.5 h-3.5" />
            <span>New Model</span>
          </button>
        </div>
      </div>

      {filtered.length === 0 ? (
        <div className="board-empty">
          <FolderOpen className="w-8 h-8 muted" />
          <h3>No assets found</h3>
          <p className="muted small">
            {search
              ? `No models matching "${search}".`
              : 'Generate your first 3D model in the Studio to see it here.'}
          </p>
          <button type="button" onClick={onGoToStudio} className="board-primary-btn mt-2">
            <span>Go to Studio</span>
            <ArrowUpRight className="w-3.5 h-3.5" />
          </button>
        </div>
      ) : (
        <div className="board-grid">
          {filtered.map((item, idx) => {
            const cleanId = (item.model_id || '').replace(/^week\d+_?/i, '');
            return (
              <article
                key={item.model_id}
                className="board-card stagger-item"
                style={{ '--stagger': Math.min(idx, 12) } as React.CSSProperties}
              >
                <div className="board-card-head">
                  <div>
                    <span className="board-card-k mono">#{cleanId}</span>
                    <h3 className="board-card-title line-clamp-1">{item.prompt}</h3>
                  </div>
                  <span className="board-date mono">{item.created_at || 'Recent'}</span>
                </div>

                <div className="board-stats-row">
                  <div className="board-stat">
                    <span>Polygons</span>
                    <b className="mono num">{item.stats.faces.toLocaleString()}</b>
                  </div>
                  <div className="board-stat">
                    <span>Decimation</span>
                    <b className="mono num">{item.decimation?.reduction_percentage || '0%'}</b>
                  </div>
                  <div className="board-stat">
                    <span>Latency</span>
                    <b className="mono num">{item.duration_seconds}s</b>
                  </div>
                </div>

                <div className="board-card-foot">
                  <div className="flex items-center gap-1.5">
                    <button
                      type="button"
                      onClick={() => onSelectModel(item)}
                      className="board-primary-btn"
                    >
                      <span>Open</span>
                      <ArrowUpRight className="w-3.5 h-3.5" />
                    </button>

                    {item.textures && (
                      <button
                        type="button"
                        onClick={() => onOpenTextures(item)}
                        className="board-ghost-btn"
                        title="Inspect PBR Texture Maps"
                      >
                        <Layers className="w-3.5 h-3.5" />
                        <span>Maps</span>
                      </button>
                    )}

                    <a
                      href={`${apiBase}${item.urls.glb}`}
                      download={`polygen_${cleanId}.glb`}
                      className="board-ghost-btn"
                      title="Download .GLB"
                    >
                      <Download className="w-3.5 h-3.5" />
                      <span>GLB</span>
                    </a>

                    {item.urls.gltf && (
                      <a
                        href={`${apiBase}${item.urls.gltf}`}
                        download={`polygen_${cleanId}.gltf`}
                        className="board-ghost-btn"
                        title="Download .GLTF"
                      >
                        <span>GLTF</span>
                      </a>
                    )}
                  </div>

                  <button
                    type="button"
                    onClick={() => onDeleteModel(item.model_id)}
                    className="board-icon-btn danger"
                    title="Delete asset"
                  >
                    <Trash2 className="w-3.5 h-3.5" />
                  </button>
                </div>
              </article>
            );
          })}
        </div>
      )}
    </div>
  );
}

export default LibraryView;
