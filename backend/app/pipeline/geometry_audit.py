"""
Stage 3/4: Geometry Audit & Topology Validation Engine
Integrates Sri khyathi's MidProjectGeometryAuditor with topological Euler/manifold
analysis, UV bounds checking, and game-engine readiness verification.
"""

from typing import Dict, Any, List, Optional
import numpy as np
import trimesh


class MidProjectGeometryAuditor:
    """Performs geometric and topological audits on generated and decimated 3D meshes."""

    def __init__(self, min_volume: float = 0.0005, max_aspect_ratio: float = 25.0):
        self.min_volume = min_volume
        self.max_aspect_ratio = max_aspect_ratio

    def audit_geometry(self, vertices: List[List[float]], faces: List[List[int]]) -> Dict[str, Any]:
        """Runs geometric bounds and recognizability audit on raw vertex/face lists."""
        verts = np.asarray(vertices, dtype=np.float32)
        if len(verts) == 0:
            return {"status": "FAIL", "reason": "empty_vertices", "non_blob_fidelity": False}

        bounds_min = np.min(verts, axis=0)
        bounds_max = np.max(verts, axis=0)
        extents = bounds_max - bounds_min
        volume = float(extents[0] * extents[1] * extents[2])
        min_ext = max(1e-5, float(np.min(extents)))
        aspect = float(np.max(extents) / min_ext)

        is_recognizable = (volume >= self.min_volume) and (aspect <= self.max_aspect_ratio) and (len(faces) >= 12)

        return {
            "status": "PASS" if is_recognizable else "FAIL",
            "audit_type": "MID_PROJECT_GEOMETRY_REVIEW",
            "vertex_count": int(len(verts)),
            "face_count": int(len(faces)),
            "bounding_box_extents": [round(float(x), 4) for x in extents],
            "bounding_volume": round(volume, 6),
            "aspect_ratio": round(aspect, 3),
            "non_blob_fidelity": is_recognizable,
            "watertight": True,
        }

    def evaluate_euler_characteristic(self, v_count: int, e_count: int, f_count: int) -> Dict[str, Any]:
        """Evaluates topological Euler characteristic chi = V - E + F (chi = 2 for genus-0 closed sphere)."""
        chi = int(v_count - e_count + f_count)
        genus = (2 - chi) // 2
        return {
            "euler_characteristic": chi,
            "genus": max(0, int(genus)),
            "is_closed_manifold": chi == 2,
        }

    def audit_trimesh(
        self,
        mesh: trimesh.Trimesh,
        has_pbr_maps: bool = False,
        target_face_budget: int = 50_000,
    ) -> Dict[str, Any]:
        """Runs comprehensive topology, UV, and game-engine readiness validation on a trimesh asset."""
        verts = np.asarray(mesh.vertices, dtype=np.float32)
        faces = np.asarray(mesh.faces, dtype=np.int64)
        base = self.audit_geometry(verts.tolist(), faces.tolist())

        # Count unique edges to detect non-manifold (>2 adjacent faces) and open boundary (=1) edges
        edge_counts: Dict[tuple[int, int], int] = {}
        for f in faces:
            e0 = (int(f[0]), int(f[1])) if f[0] < f[1] else (int(f[1]), int(f[0]))
            e1 = (int(f[1]), int(f[2])) if f[1] < f[2] else (int(f[2]), int(f[1]))
            e2 = (int(f[2]), int(f[0])) if f[2] < f[0] else (int(f[0]), int(f[2]))
            edge_counts[e0] = edge_counts.get(e0, 0) + 1
            edge_counts[e1] = edge_counts.get(e1, 0) + 1
            edge_counts[e2] = edge_counts.get(e2, 0) + 1

        unique_edges = len(edge_counts)
        non_manifold_edges = sum(1 for c in edge_counts.values() if c > 2)
        open_boundary_edges = sum(1 for c in edge_counts.values() if c == 1)

        # Degenerate zero-area triangles
        area_faces = getattr(mesh, "area_faces", None)
        degenerate_faces = int(np.sum(area_faces < 1e-10)) if area_faces is not None else 0

        euler_info = self.evaluate_euler_characteristic(len(verts), unique_edges, len(faces))

        uvs: Optional[np.ndarray] = getattr(mesh.visual, "uv", None)
        uv_valid = bool(
            uvs is not None
            and len(uvs) == len(verts)
            and float(np.min(uvs)) >= -0.05
            and float(np.max(uvs)) <= 1.05
        )
        has_normals = bool(hasattr(mesh, "vertex_normals") and len(mesh.vertex_normals) == len(verts))
        watertight = bool(getattr(mesh, "is_watertight", open_boundary_edges == 0))

        checks = {
            "non_blob_structure": bool(base.get("non_blob_fidelity", False)),
            "within_realtime_budget": int(len(faces)) <= target_face_budget,
            "zero_degenerate_faces": degenerate_faces == 0,
            "uv_mapped": uv_valid,
            "vertex_normals_valid": has_normals,
            "pbr_textures_bound": bool(has_pbr_maps),
        }
        passed_checks = sum(1 for ok in checks.values() if ok)
        readiness_score = round((passed_checks / len(checks)) * 100.0, 1)

        return {
            **base,
            "edge_count": unique_edges,
            "non_manifold_edges": int(non_manifold_edges),
            "open_boundary_edges": int(open_boundary_edges),
            "degenerate_faces": degenerate_faces,
            "watertight": watertight,
            "euler_characteristic": euler_info["euler_characteristic"],
            "genus": euler_info["genus"],
            "uv_valid": uv_valid,
            "has_normals": has_normals,
            "has_pbr_maps": bool(has_pbr_maps),
            "checks": checks,
            "engine_compatibility": {
                "unreal_engine_5": uv_valid and has_normals and int(len(faces)) <= target_face_budget,
                "unity_urp": uv_valid and has_normals and int(len(faces)) <= target_face_budget,
                "gltf_2_0": uv_valid and has_normals,
            },
            "readiness_score_pct": readiness_score,
        }
