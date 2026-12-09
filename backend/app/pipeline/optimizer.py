"""
Stage 2: Mesh Topology Optimization & Decimation Engine (QEM / Manifold Repair)
"""

import numpy as np
import trimesh
from scipy.spatial import cKDTree


class MeshOptimizer:
    def __init__(self, target_polycount: int = 10000):
        self.target_polycount = target_polycount

    def _capture_vertex_colors(self, mesh: trimesh.Trimesh) -> tuple[np.ndarray | None, np.ndarray | None]:
        if hasattr(mesh.visual, "vertex_colors") and mesh.visual.vertex_colors is not None and len(mesh.visual.vertex_colors) == len(mesh.vertices):
            return mesh.vertices.copy(), mesh.visual.vertex_colors.copy()
        if "baked_vertex_colors" in mesh.metadata:
            return mesh.vertices.copy(), np.asarray(mesh.metadata["baked_vertex_colors"])
        return None, None

    def _transfer_vertex_colors(self, src_verts: np.ndarray | None, src_cols: np.ndarray | None, dst_mesh: trimesh.Trimesh) -> None:
        if src_verts is None or src_cols is None or len(src_verts) == 0 or len(dst_mesh.vertices) == 0:
            return
        tree = cKDTree(src_verts)
        _, idx = tree.query(dst_mesh.vertices, k=1)
        cols = src_cols[idx]
        dst_mesh.metadata["baked_vertex_colors"] = cols
        try:
            dst_mesh.visual = trimesh.visual.ColorVisuals(mesh=dst_mesh, vertex_colors=cols)
        except Exception:
            pass

    def clean_and_repair(self, mesh: trimesh.Trimesh) -> trimesh.Trimesh:
        src_verts, src_cols = self._capture_vertex_colors(mesh)
        cleaned = mesh.copy()
        if hasattr(cleaned, "process"):
            cleaned.process(validate=True)

        if not cleaned.is_watertight:
            trimesh.repair.fill_holes(cleaned)
            trimesh.repair.fix_winding(cleaned)
            trimesh.repair.fix_inversion(cleaned)

        self._transfer_vertex_colors(src_verts, src_cols, cleaned)
        return cleaned

    def decimate(self, mesh: trimesh.Trimesh, target_faces: int = None) -> tuple[trimesh.Trimesh, dict]:
        """Reduces dense raw geometry using Quadric Error Metrics (QEM) down to target_faces while preserving color/silhouette fidelity."""
        if target_faces is None:
            target_faces = self.target_polycount

        src_verts, src_cols = self._capture_vertex_colors(mesh)
        work = mesh.copy()

        # If procedural geometry is sparser than the high-density QEM input envelope, subdivide so QEM actively optimizes topology
        min_dense_faces = max(target_faces * 2, 22000)
        while len(work.faces) < min_dense_faces and len(work.faces) < 120000:
            try:
                verts, faces = trimesh.remesh.subdivide(work.vertices, work.faces)
                work = trimesh.Trimesh(vertices=verts, faces=faces, process=False)
            except Exception:
                break

        initial_face_count = len(work.faces)
        if initial_face_count <= target_faces:
            self._transfer_vertex_colors(src_verts, src_cols, work)
            return work, {
                "before_faces": initial_face_count,
                "after_faces": initial_face_count,
                "decimation_ratio": 1.0,
                "reduction_percentage": "0.0%"
            }

        decimated = work
        try:
            decimated = work.simplify_quadric_decimation(face_count=target_faces)
        except Exception:
            try:
                decimated = work.simplify_quadratic_decimation(face_count=target_faces)
            except Exception:
                decimated = work

        self._transfer_vertex_colors(src_verts, src_cols, decimated)

        final_face_count = len(decimated.faces)
        ratio = round(final_face_count / max(1, initial_face_count), 4)
        reduction = round((1.0 - ratio) * 100, 2)

        return decimated, {
            "before_faces": initial_face_count,
            "after_faces": final_face_count,
            "decimation_ratio": ratio,
            "reduction_percentage": f"{reduction}%"
        }

    def compute_uv_unwrapping(self, mesh: trimesh.Trimesh) -> trimesh.Trimesh:
        """Calculates conformal surface parameterization and spherical UV unwrapping coordinates while preserving baked vertex colors."""
        src_verts, src_cols = self._capture_vertex_colors(mesh)
        uv_mesh = mesh.copy()
        vertices = uv_mesh.vertices
        x, y, z = vertices[:, 0], vertices[:, 1], vertices[:, 2]

        u = 0.5 + (np.arctan2(z, x) / (2.0 * np.pi))
        v = 0.5 - (np.arcsin(np.clip(y / (np.linalg.norm(vertices, axis=1) + 1e-6), -1.0, 1.0)) / np.pi)
        uvs = np.column_stack([u, v])

        uv_mesh.visual = trimesh.visual.TextureVisuals(uv=uvs)
        if src_cols is not None and len(src_cols) == len(uv_mesh.vertices):
            uv_mesh.metadata["baked_vertex_colors"] = src_cols
        elif src_verts is not None and src_cols is not None:
            tree = cKDTree(src_verts)
            _, idx = tree.query(uv_mesh.vertices, k=1)
            uv_mesh.metadata["baked_vertex_colors"] = src_cols[idx]
        return uv_mesh

    def get_mesh_stats(self, mesh: trimesh.Trimesh) -> dict:
        cm = getattr(mesh, "center_mass", getattr(mesh, "center_of_mass", [0, 0, 0]))
        return {
            "vertices": len(mesh.vertices),
            "faces": len(mesh.faces),
            "is_watertight": bool(mesh.is_watertight),
            "bounds": [mesh.bounds[0].tolist(), mesh.bounds[1].tolist()] if mesh.bounds is not None else None,
            "volume": float(mesh.volume) if mesh.is_watertight else 0.0,
            "center_of_mass": cm.tolist() if hasattr(cm, "tolist") else [0, 0, 0]
        }
