"""
Stage 4: Multi-LOD Generation Engine (LOD0, LOD1, LOD2, LOD3)
Generates discrete Level of Detail hierarchies for Unreal Engine 5 Nanite/LOD groups and Unity URP/HDRP.
"""

from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Dict, Any, List, Optional
import numpy as np
from scipy.spatial import cKDTree
import trimesh

from app.pipeline.optimizer import MeshOptimizer
from app.pipeline.texture import TextureEngine


@dataclass
class LODSpecification:
    level: str
    target_ratio: float
    screen_size_threshold: float
    face_count: int
    vertex_count: int
    hausdorff_error: float
    reduction_percentage: str
    is_master: bool = False


class LODGenerator:
    """
    Multi-LOD generator creating cascaded level-of-detail meshes from master 3D assets.
    Default screen size thresholds correspond to industry-standard game engine settings:
      LOD0: 1.00 (Full fidelity, hero closeup, screen size >= 0.70)
      LOD1: 0.50 (50% polycount, mid-range view, screen size >= 0.40)
      LOD2: 0.25 (25% polycount, distance view, screen size >= 0.15)
      LOD3: 0.10 (10% polycount, far background proxy, screen size >= 0.05)
    """

    DEFAULT_LOD_CONFIG = {
        "LOD0": {"ratio": 1.00, "screen_threshold": 0.70},
        "LOD1": {"ratio": 0.50, "screen_threshold": 0.40},
        "LOD2": {"ratio": 0.25, "screen_threshold": 0.15},
        "LOD3": {"ratio": 0.10, "screen_threshold": 0.05},
    }

    def __init__(self, optimizer: Optional[MeshOptimizer] = None):
        self.optimizer = optimizer or MeshOptimizer()

    def compute_hausdorff_error(self, master_mesh: trimesh.Trimesh, decimated_mesh: trimesh.Trimesh) -> float:
        """
        Approximates one-sided Hausdorff geometric distance between master and decimated mesh vertices.
        Returns normalized error relative to the master mesh bounding box diagonal.
        """
        if master_mesh is None or decimated_mesh is None:
            return 0.0
        if len(master_mesh.vertices) == 0 or len(decimated_mesh.vertices) == 0:
            return 0.0

        # Sample points on master vertices against decimated surface
        try:
            sample_pts = master_mesh.vertices[:min(500, len(master_mesh.vertices))]
            _, distances, _ = trimesh.proximity.closest_point(decimated_mesh, sample_pts)
            max_dist = float(np.max(distances))
        except Exception:
            # Fallback simple bounding box difference
            max_dist = float(np.linalg.norm(master_mesh.bounds[1] - decimated_mesh.bounds[1]))

        diagonal = float(np.linalg.norm(master_mesh.bounds[1] - master_mesh.bounds[0]))
        if diagonal > 1e-6:
            return round(max_dist / diagonal, 5)
        return round(max_dist, 5)

    def _transfer_uvs_and_material(
        self,
        source_mesh: trimesh.Trimesh,
        target_mesh: trimesh.Trimesh,
        pbr_maps: Optional[Dict[str, Any]] = None,
    ) -> trimesh.Trimesh:
        """Transfers nearest UV parameterization from LOD0 onto decimated LODs and binds PBR materials."""
        out = target_mesh.copy()
        src_uv = getattr(source_mesh.visual, "uv", None)
        if src_uv is not None and len(src_uv) == len(source_mesh.vertices) and len(out.vertices) > 0:
            tree = cKDTree(source_mesh.vertices)
            _, idx = tree.query(out.vertices, k=1)
            out.visual = trimesh.visual.TextureVisuals(uv=np.asarray(src_uv)[idx])
        elif pbr_maps is not None:
            out = self.optimizer.compute_uv_unwrapping(out)

        if pbr_maps and all(k in pbr_maps for k in ("albedo", "normal", "roughness", "metalness")):
            out = TextureEngine().apply_textures_to_mesh(out, pbr_maps)
        return out

    def generate_lods(
        self,
        master_mesh: trimesh.Trimesh,
        custom_ratios: Optional[Dict[str, float]] = None,
        pbr_maps: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        Generates full LOD hierarchy for a given trimesh object.
        Returns dictionary containing mesh instances, metadata, and engine export thresholds.
        """
        # Preserve original UVs before clean_and_repair in case repair rebuilds visual container
        src_uv = getattr(master_mesh.visual, "uv", None)
        clean_master = self.optimizer.clean_and_repair(master_mesh)
        if src_uv is not None and len(src_uv) == len(master_mesh.vertices):
            clean_master = self._transfer_uvs_and_material(master_mesh, clean_master, pbr_maps=None)
        elif pbr_maps is not None:
            clean_master = self.optimizer.compute_uv_unwrapping(clean_master)

        initial_faces = len(clean_master.faces)
        initial_verts = len(clean_master.vertices)

        config = {}
        for lod_name, defaults in self.DEFAULT_LOD_CONFIG.items():
            ratio = defaults["ratio"]
            if custom_ratios and lod_name in custom_ratios:
                ratio = custom_ratios[lod_name]
            config[lod_name] = {
                "ratio": ratio,
                "screen_threshold": defaults["screen_threshold"]
            }

        lods: Dict[str, trimesh.Trimesh] = {}
        specs: Dict[str, LODSpecification] = {}

        for lod_name, cfg in config.items():
            target_ratio = cfg["ratio"]
            screen_threshold = cfg["screen_threshold"]

            if lod_name == "LOD0" or target_ratio >= 1.0:
                lod_mesh = self._transfer_uvs_and_material(clean_master, clean_master, pbr_maps=pbr_maps)
                specs[lod_name] = LODSpecification(
                    level=lod_name,
                    target_ratio=1.0,
                    screen_size_threshold=screen_threshold,
                    face_count=initial_faces,
                    vertex_count=initial_verts,
                    hausdorff_error=0.0,
                    reduction_percentage="0.0%",
                    is_master=True
                )
            else:
                target_faces = max(12, int(initial_faces * target_ratio))
                # Simplify directly via QEM without forced pre-subdivision so each LOD shrinks strictly below LOD0
                try:
                    decimated = clean_master.simplify_quadric_decimation(face_count=target_faces)
                except Exception:
                    try:
                        decimated = clean_master.simplify_quadratic_decimation(face_count=target_faces)
                    except Exception:
                        decimated = clean_master.copy()
                if len(decimated.faces) == 0:
                    decimated = clean_master.copy()

                lod_mesh = self._transfer_uvs_and_material(clean_master, decimated, pbr_maps=pbr_maps)
                error = self.compute_hausdorff_error(clean_master, lod_mesh)
                final_faces = len(lod_mesh.faces)
                reduction = round((1.0 - (final_faces / max(1, initial_faces))) * 100.0, 2)
                specs[lod_name] = LODSpecification(
                    level=lod_name,
                    target_ratio=target_ratio,
                    screen_size_threshold=screen_threshold,
                    face_count=final_faces,
                    vertex_count=len(lod_mesh.vertices),
                    hausdorff_error=error,
                    reduction_percentage=f"{reduction}%",
                    is_master=False
                )

            lods[lod_name] = lod_mesh

        return {
            "lods": lods,
            "specifications": {k: asdict(v) for k, v in specs.items()},
            "summary": {
                "master_faces": initial_faces,
                "lod_count": len(lods),
                "max_reduction": specs["LOD3"].reduction_percentage,
                "max_hausdorff_error": specs["LOD3"].hausdorff_error
            }
        }

    def export_lods(
        self,
        output_dir: Path,
        model_id: str,
        lods: Dict[str, trimesh.Trimesh]
    ) -> Dict[str, str]:
        """
        Saves individual LOD meshes as standard .glb (with fallback .obj) in the model output directory.
        """
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        paths: Dict[str, str] = {}

        for lod_name, mesh in lods.items():
            filename = f"{model_id}_{lod_name.lower()}.glb"
            file_path = output_dir / filename
            try:
                glb_bytes = trimesh.exchange.gltf.export_glb(mesh)
                file_path.write_bytes(glb_bytes)
            except Exception:
                filename = f"{model_id}_{lod_name.lower()}.obj"
                file_path = output_dir / filename
                mesh.export(str(file_path), file_type="obj")

            paths[lod_name] = str(file_path)

        return paths


class ContinuousLODMorpher:
    """Computes geomorph vertex displacement vectors between discrete LOD hierarchies."""

    def __init__(self, base_vertices: List[List[float]], target_vertices: List[List[float]]):
        self.base_vertices = base_vertices
        self.target_vertices = target_vertices

    def interpolate_positions(self, t: float) -> List[List[float]]:
        t_clamped = float(np.clip(t, 0.0, 1.0))
        morphed = []
        n = min(len(self.base_vertices), len(self.target_vertices))
        for i in range(n):
            v0 = self.base_vertices[i]
            v1 = self.target_vertices[i]
            morphed.append([
                float((1.0 - t_clamped) * v0[0] + t_clamped * v1[0]),
                float((1.0 - t_clamped) * v0[1] + t_clamped * v1[1]),
                float((1.0 - t_clamped) * v0[2] + t_clamped * v1[2]),
            ])
        return morphed
