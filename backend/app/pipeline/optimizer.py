"""
Stage 2: Mesh Topology Optimization & Decimation Engine (QEM / Manifold Repair)
"""

import math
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
        """Repairs each color/component group independently so seam vertices never merge and bleed colors."""
        src_verts, src_cols = self._capture_vertex_colors(mesh)
        if src_cols is not None and len(src_cols) == len(mesh.vertices) and len(mesh.faces) > 0:
            v_rgb = np.asarray(src_cols[:, :3], dtype=np.uint8)
            faces = np.asarray(mesh.faces)
            verts = np.asarray(mesh.vertices)
            face_rgb = np.median(v_rgb[faces].astype(np.float32), axis=1).astype(np.uint8)
            quant = (face_rgb // 18) * 18
            uniq_keys, inverse = np.unique(quant, axis=0, return_inverse=True)

            repaired_parts = []
            for b in range(len(uniq_keys)):
                f_mask = inverse == b
                if not np.any(f_mask):
                    continue
                b_faces = faces[f_mask]
                used_v, local_f = np.unique(b_faces.ravel(), return_inverse=True)
                sub = trimesh.Trimesh(vertices=verts[used_v], faces=local_f.reshape(-1, 3), process=True)
                if len(sub.faces) == 0:
                    continue
                if not sub.is_watertight:
                    trimesh.repair.fill_holes(sub)
                    trimesh.repair.fix_winding(sub)
                    trimesh.repair.fix_inversion(sub)
                group_col = np.clip(np.median(face_rgb[f_mask], axis=0), 0, 255).astype(np.uint8)
                rgba = np.tile(np.array([*group_col, 255], dtype=np.uint8), (len(sub.vertices), 1))
                sub.visual = trimesh.visual.ColorVisuals(mesh=sub, vertex_colors=rgba)
                repaired_parts.append(sub)

            if repaired_parts:
                out = trimesh.util.concatenate(repaired_parts)
                if hasattr(out.visual, "vertex_colors") and out.visual.vertex_colors is not None:
                    out.metadata["baked_vertex_colors"] = out.visual.vertex_colors.copy()
                return out

        cleaned = mesh.copy()
        if hasattr(cleaned, "process"):
            cleaned.process(validate=True)
        if not cleaned.is_watertight:
            trimesh.repair.fill_holes(cleaned)
            trimesh.repair.fix_winding(cleaned)
            trimesh.repair.fix_inversion(cleaned)
        self._transfer_vertex_colors(src_verts, src_cols, cleaned)
        return cleaned

    def _simplify_component(self, part: trimesh.Trimesh, target_faces: int) -> trimesh.Trimesh:
        """Runs QEM decimation on a single connected component while preventing extent or shell collapse."""
        if len(part.faces) <= max(24, target_faces):
            return part
        try:
            dec = part.simplify_quadric_decimation(face_count=max(12, target_faces))
        except Exception:
            try:
                dec = part.simplify_quadratic_decimation(face_count=max(12, target_faces))
            except Exception:
                return part

        if len(dec.faces) == 0 or part.extents is None or dec.extents is None:
            return part

        for axis in range(3):
            orig_e = float(part.extents[axis])
            if orig_e > 1e-4 and float(dec.extents[axis]) < orig_e * 0.80:
                return part
        return dec

    def simplify_preserving_components(self, mesh: trimesh.Trimesh, target_faces: int) -> trimesh.Trimesh:
        """Simplifies multi-part assemblies per connected component so flat boxes and thin limbs never vanish."""
        parts = [p for p in mesh.split(only_watertight=False) if len(p.faces) > 0]
        if len(parts) <= 1:
            return self._simplify_component(mesh, target_faces)

        total_faces = max(1, sum(len(p.faces) for p in parts))
        total_area = max(1e-6, sum(float(getattr(p, "area", 0.0) or 0.0) for p in parts))
        simplified_parts = []
        for p in parts:
            # Blend area share and face share so large low-poly boxes (chair seat/back) keep proportional budget
            face_share = len(p.faces) / total_faces
            area_share = (float(getattr(p, "area", 0.0) or 0.0)) / total_area
            share = 0.5 * face_share + 0.5 * area_share
            comp_target = max(24, int(round(target_faces * share)))
            simplified_parts.append(self._simplify_component(p, comp_target))

        return trimesh.util.concatenate(simplified_parts)

    def decimate(self, mesh: trimesh.Trimesh, target_faces: int = None) -> tuple[trimesh.Trimesh, dict]:
        """Reduces polycount using component-isolated QEM while preserving exact per-component colors."""
        if target_faces is None:
            target_faces = self.target_polycount

        src_verts, src_cols = self._capture_vertex_colors(mesh)
        parts_with_cols: list[tuple[trimesh.Trimesh, np.ndarray | None]] = []

        if src_cols is not None and len(src_cols) == len(mesh.vertices) and len(mesh.faces) > 0:
            v_rgb = np.asarray(src_cols[:, :3], dtype=np.uint8)
            faces = np.asarray(mesh.faces)
            verts = np.asarray(mesh.vertices)
            face_rgb = np.median(v_rgb[faces].astype(np.float32), axis=1).astype(np.uint8)
            quant = (face_rgb // 18) * 18
            uniq_keys, inverse = np.unique(quant, axis=0, return_inverse=True)
            for b in range(len(uniq_keys)):
                f_mask = inverse == b
                if not np.any(f_mask):
                    continue
                b_faces = faces[f_mask]
                used_v, local_f = np.unique(b_faces.ravel(), return_inverse=True)
                group_mesh = trimesh.Trimesh(vertices=verts[used_v], faces=local_f.reshape(-1, 3), process=False)
                col_rgba = np.array([*np.clip(np.median(face_rgb[f_mask], axis=0), 0, 255).astype(np.uint8), 255], dtype=np.uint8)
                for sub in ([s for s in group_mesh.split(only_watertight=False) if len(s.faces) > 0] or [group_mesh]):
                    parts_with_cols.append((sub, col_rgba))
        else:
            for sub in ([s for s in mesh.split(only_watertight=False) if len(s.faces) > 0] or [mesh.copy()]):
                parts_with_cols.append((sub, None))

        # Subdivide per component with process=True while preserving each part's isolated color
        min_dense_faces = max(target_faces * 2, 22000)
        current_faces = sum(len(p.faces) for p, _ in parts_with_cols)
        while current_faces < min_dense_faces and current_faces < 120000:
            next_items = []
            for p, col_rgba in parts_with_cols:
                try:
                    verts, faces = trimesh.remesh.subdivide(p.vertices, p.faces)
                    next_items.append((trimesh.Trimesh(vertices=verts, faces=faces, process=True), col_rgba))
                except Exception:
                    next_items.append((p, col_rgba))
            new_total = sum(len(p.faces) for p, _ in next_items)
            if new_total <= current_faces:
                break
            parts_with_cols = next_items
            current_faces = new_total

        initial_face_count = current_faces
        if initial_face_count <= target_faces:
            out_parts = []
            for p, col_rgba in parts_with_cols:
                pc = p.copy()
                if col_rgba is not None:
                    pc.visual = trimesh.visual.ColorVisuals(mesh=pc, vertex_colors=np.tile(col_rgba, (len(pc.vertices), 1)))
                out_parts.append(pc)
            work = trimesh.util.concatenate(out_parts) if len(out_parts) > 1 else out_parts[0]
            if col_rgba is None:
                self._transfer_vertex_colors(src_verts, src_cols, work)
            elif hasattr(work.visual, "vertex_colors") and work.visual.vertex_colors is not None:
                work.metadata["baked_vertex_colors"] = work.visual.vertex_colors.copy()
            return work, {
                "before_faces": initial_face_count,
                "after_faces": initial_face_count,
                "decimation_ratio": 1.0,
                "reduction_percentage": "0.0%"
            }

        total_area = max(1e-6, sum(float(getattr(p, "area", 0.0) or 0.0) for p, _ in parts_with_cols))
        dec_parts = []
        for p, col_rgba in parts_with_cols:
            if len(parts_with_cols) == 1:
                sp = self._simplify_component(p, target_faces)
            else:
                face_share = len(p.faces) / max(1, initial_face_count)
                area_share = (float(getattr(p, "area", 0.0) or 0.0)) / total_area
                comp_target = max(24, int(round(target_faces * (0.5 * face_share + 0.5 * area_share))))
                sp = self._simplify_component(p, comp_target)
            if col_rgba is not None:
                sp.visual = trimesh.visual.ColorVisuals(mesh=sp, vertex_colors=np.tile(col_rgba, (len(sp.vertices), 1)))
            dec_parts.append(sp)

        decimated = trimesh.util.concatenate(dec_parts) if len(dec_parts) > 1 else dec_parts[0]
        if any(c is None for _, c in parts_with_cols):
            self._transfer_vertex_colors(src_verts, src_cols, decimated)
        elif hasattr(decimated.visual, "vertex_colors") and decimated.visual.vertex_colors is not None:
            decimated.metadata["baked_vertex_colors"] = decimated.visual.vertex_colors.copy()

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
        """Packs per-color components into non-overlapping UV atlas tiles so PBR textures never bleed across parts."""
        src_verts, src_cols = self._capture_vertex_colors(mesh)
        uv_mesh = mesh.copy()

        if (
            src_cols is not None
            and len(src_cols) == len(uv_mesh.vertices)
            and len(uv_mesh.faces) > 0
        ):
            v_rgb = np.asarray(src_cols[:, :3], dtype=np.uint8)
            faces = np.asarray(uv_mesh.faces)
            verts = np.asarray(uv_mesh.vertices)
            face_rgb = np.median(v_rgb[faces].astype(np.float32), axis=1).astype(np.uint8)
            quant = (face_rgb // 18) * 18
            uniq_keys, inverse = np.unique(quant, axis=0, return_inverse=True)

            # Cap distinct material tiles at 16 (4x4 grid) by merging rarest into nearest palette color
            if len(uniq_keys) > 16:
                counts = np.bincount(inverse)
                top_idx = np.argsort(-counts)[:16]
                top_keys = uniq_keys[top_idx]
                dists = np.linalg.norm(
                    uniq_keys[:, None, :].astype(np.float32) - top_keys[None, :, :].astype(np.float32),
                    axis=2,
                )
                remap = np.argmin(dists, axis=1)
                inverse = remap[inverse]
                n_buckets = 16
            else:
                n_buckets = len(uniq_keys)

            grid = max(1, math.ceil(math.sqrt(n_buckets)))
            pad = 0.14 / grid
            tile_span = (1.0 / grid) - 2.0 * pad

            all_verts = []
            all_faces = []
            all_uvs = []
            all_cols = []
            tile_meta = []
            vert_offset = 0

            for b in range(n_buckets):
                f_mask = inverse == b
                if not np.any(f_mask):
                    continue
                b_faces = faces[f_mask]
                used_v, local_f = np.unique(b_faces.ravel(), return_inverse=True)
                local_f = local_f.reshape(-1, 3)
                sub_verts = verts[used_v]
                sub_cols = src_cols[used_v]

                # Local planar projection within tile [0, 1] -> mapped to glTF UV rect
                mins = sub_verts.min(axis=0)
                spans = np.maximum(sub_verts.max(axis=0) - mins, 1e-5)
                loc_u = np.clip((sub_verts[:, 0] - mins[0]) / spans[0] * 0.7 + (sub_verts[:, 2] - mins[2]) / spans[2] * 0.3, 0.0, 1.0)
                loc_v = np.clip((sub_verts[:, 1] - mins[1]) / spans[1] * 0.7 + (sub_verts[:, 2] - mins[2]) / spans[2] * 0.3, 0.0, 1.0)

                tile_idx = len(tile_meta)
                col_i = tile_idx % grid
                row_i = tile_idx // grid
                u = (col_i / grid) + pad + loc_u * tile_span
                # trimesh stores OpenGL V (0=bottom, 1=top) and flips v -> 1-v on GLB export; invert here so glTF samples PIL (row_i) directly
                v = 1.0 - ((row_i / grid) + pad + loc_v * tile_span)

                tile_rgb = np.clip(np.median(face_rgb[f_mask], axis=0), 0, 255).astype(int).tolist()
                clean_sub_cols = np.tile(np.array([*tile_rgb, 255], dtype=np.uint8), (len(sub_verts), 1))
                all_verts.append(sub_verts)
                all_faces.append(local_f + vert_offset)
                all_uvs.append(np.column_stack([u, v]))
                all_cols.append(clean_sub_cols)
                tile_meta.append({"col": int(col_i), "row": int(row_i), "rgb": tile_rgb})
                vert_offset += len(sub_verts)

            if all_faces:
                packed_verts = np.vstack(all_verts)
                packed_faces = np.vstack(all_faces)
                packed_uvs = np.vstack(all_uvs)
                packed_cols = np.vstack(all_cols)
                uv_mesh = trimesh.Trimesh(vertices=packed_verts, faces=packed_faces, process=False)
                uv_mesh.visual = trimesh.visual.TextureVisuals(uv=packed_uvs)
                uv_mesh.metadata["baked_vertex_colors"] = packed_cols
                uv_mesh.metadata["color_atlas"] = {"grid": grid, "tiles": tile_meta}
                return uv_mesh

        # Single-color / no-vertex-color fallback: centered spherical parameterization
        vertices = uv_mesh.vertices
        center = uv_mesh.bounds.mean(axis=0) if len(vertices) > 0 else np.zeros(3)
        rel = vertices - center
        x, y, z = rel[:, 0], rel[:, 1], rel[:, 2]
        u = 0.5 + (np.arctan2(z, x) / (2.0 * np.pi))
        v = 0.5 - (np.arcsin(np.clip(y / (np.linalg.norm(rel, axis=1) + 1e-6), -1.0, 1.0)) / np.pi)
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
