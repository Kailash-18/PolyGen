export interface MeshStats {
  vertices: number;
  faces: number;
  is_watertight: boolean;
  bounds: number[][] | null;
  volume: number;
  center_of_mass: number[];
}

export interface DecimationStats {
  before_faces: number;
  after_faces: number;
  decimation_ratio: number;
  reduction_percentage: string;
}

export interface LodSpec {
  level: string;
  target_ratio: number;
  screen_size_threshold: number;
  face_count: number;
  vertex_count: number;
  hausdorff_error: number;
  reduction_percentage: string;
  is_master: boolean;
}

export interface ColliderPrimitiveSpec {
  collider_type: string;
  volume: number;
  surface_area: number;
  vertex_count: number;
  face_count: number;
  center_of_mass: number[];
  extents: number[];
  engine_identifier: string;
}

export interface RigidBodyReport {
  density_kg_m3: number;
  mass_kg: number;
  volume_m3: number;
  center_of_mass: number[];
  inertia_tensor: number[][];
  principal_moments: number[];
  stability_tipping_angle_deg: number;
  is_stable: boolean;
}

export interface EngineeringReport {
  model_id: string;
  topology_audit: {
    status: string;
    vertex_count: number;
    face_count: number;
    edge_count: number;
    non_manifold_edges: number;
    open_boundary_edges: number;
    degenerate_faces: number;
    watertight: boolean;
    euler_characteristic: number;
    genus: number;
    uv_valid: boolean;
    has_normals: boolean;
    has_pbr_maps: boolean;
    readiness_score_pct: number;
    engine_compatibility: {
      unreal_engine_5: boolean;
      unity_urp: boolean;
      gltf_2_0: boolean;
    };
  };
  gpu_vertex_cache: {
    acmr_fifo32: number;
    triangle_count: number;
  };
  draco_compression: {
    raw_size_bytes: number;
    compressed_size_bytes: number;
    space_saving_pct: number;
    compression_ratio: number;
  };
  rigid_body: RigidBodyReport;
  lods?: Record<string, LodSpec> | null;
  lod_urls?: Record<string, string> | null;
  collision_manifest?: Record<string, ColliderPrimitiveSpec> | null;
  collider_glb_url?: string | null;
  applied_preset?: string | null;
  khr_extensions?: Record<string, Record<string, unknown>> | null;
}

export interface PbrPresetItem {
  id: string;
  name: string;
  category: string;
  description: string;
  base_color_rgb: number[];
  roughness: number;
  metalness: number;
  emissive_intensity: number;
  clearcoat: number;
}

export interface ModelMetadata {
  model_id: string;
  prompt: string;
  duration_seconds: number;
  created_at?: string;
  stats: MeshStats;
  decimation: DecimationStats;
  textures?: {
    albedo?: string;
    normal?: string;
    roughness?: string;
    metalness?: string;
  };
  urls: {
    glb: string;
    gltf?: string;
    obj: string;
  };
  lods?: Record<string, LodSpec>;
  lod_urls?: Record<string, string>;
  collider_glb_url?: string;
  applied_preset?: string;
}

export interface ProgressUpdate {
  step: number;
  total_steps: number;
  stage: string;
  progress: number;
  message: string;
  result?: ModelMetadata;
}

export interface UserProfile {
  name: string;
  displayName?: string;
  email: string;
  role: string;
  plan: string;
  avatar: string;
}

export type ThemeMode = 'dark' | 'light';
export type ActiveTab = 'studio' | 'explore' | 'library' | 'audit';
export type RenderMode = 'pbr' | 'overlay' | 'shaded' | 'wireframe';
export type CameraPreset = 'default' | 'front' | 'top' | 'side' | 'isometric';
export type HdriPreset = 'studio' | 'industrial' | 'sunset' | 'night';

export interface ViewportSettings {
  showGrid: boolean;
  showShadows: boolean;
  showBounds?: boolean;
  showCollider?: boolean;
  turntableSpeed?: number;
  clayColor: string;
  wireframeColor: string;
  roughnessMultiplier: number;
  metalnessMultiplier: number;
  hdriPreset?: HdriPreset;
  envIntensity?: number;
}
