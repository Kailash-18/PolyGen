"""
Stage 3: PBR Texture Generation & Material Parameterization Engine
Synthesizes 1024px multi-map PBR textures: Albedo, Tangent Normal, Roughness, Metalness,
and packs them into glTF 2.0 PBRMaterial for GLB/GLTF export and Three.js rendering.
"""

import hashlib
import numpy as np
from PIL import Image, ImageFilter
from scipy.spatial import cKDTree
import trimesh


class TextureEngine:
    def __init__(self, resolution: int = 1024):
        self.resolution = resolution

    def _analyze_palette(self, prompt: str) -> tuple[np.ndarray, np.ndarray, float, float]:
        """Determines base color, accent color, target roughness, and metalness from prompt."""
        p = prompt.lower()

        base_col = np.array([160, 168, 180], dtype=np.float32)
        accent_col = np.array([218, 175, 55], dtype=np.float32)
        roughness = 0.28
        metalness = 0.85

        if any(w in p for w in ["gold", "golden", "brass", "bronze", "gilded", "trophy", "crown"]):
            base_col = np.array([225, 182, 50], dtype=np.float32)
            accent_col = np.array([245, 215, 110], dtype=np.float32)
            roughness = 0.22
            metalness = 0.92
        elif any(w in p for w in ["silver", "chrome", "platinum", "titanium", "mirror", "steel"]):
            base_col = np.array([218, 224, 232], dtype=np.float32)
            accent_col = np.array([245, 248, 255], dtype=np.float32)
            roughness = 0.16
            metalness = 0.95
        elif any(w in p for w in ["obsidian", "dark", "shadow", "black", "carbon", "stealth"]):
            base_col = np.array([34, 37, 45], dtype=np.float32)
            accent_col = np.array([72, 78, 92], dtype=np.float32)
            roughness = 0.35
            metalness = 0.65
        elif any(w in p for w in ["blue", "sapphire", "azure", "cobalt", "ice", "frost"]):
            base_col = np.array([35, 115, 235], dtype=np.float32)
            accent_col = np.array([120, 215, 255], dtype=np.float32)
            roughness = 0.22
            metalness = 0.45
        elif any(w in p for w in ["red", "crimson", "ruby", "scarlet", "blood", "fire"]):
            base_col = np.array([215, 32, 55], dtype=np.float32)
            accent_col = np.array([255, 95, 115], dtype=np.float32)
            roughness = 0.30
            metalness = 0.35
        elif any(w in p for w in ["green", "emerald", "jade", "forest", "toxic", "poison"]):
            base_col = np.array([35, 175, 75], dtype=np.float32)
            accent_col = np.array([110, 240, 140], dtype=np.float32)
            roughness = 0.28
            metalness = 0.40
        elif any(w in p for w in ["purple", "violet", "amethyst", "void", "royal"]):
            base_col = np.array([145, 45, 225], dtype=np.float32)
            accent_col = np.array([215, 120, 255], dtype=np.float32)
            roughness = 0.24
            metalness = 0.55
        elif any(w in p for w in ["wood", "wooden", "oak", "mahogany", "bark", "cedar", "violin", "guitar", "piano"]):
            base_col = np.array([124, 76, 44], dtype=np.float32)
            accent_col = np.array([86, 50, 28], dtype=np.float32)
            roughness = 0.62
            metalness = 0.04
        elif any(w in p for w in ["stone", "marble", "rock", "granite", "concrete", "castle", "tower", "terracotta", "amphora", "vase"]):
            base_col = np.array([186, 178, 168], dtype=np.float32)
            accent_col = np.array([140, 134, 128], dtype=np.float32)
            roughness = 0.78
            metalness = 0.05
        elif any(w in p for w in ["leather"]):
            base_col = np.array([96, 60, 40], dtype=np.float32)
            accent_col = np.array([72, 42, 26], dtype=np.float32)
            roughness = 0.68
            metalness = 0.05
        elif any(w in p for w in ["cyber", "neon", "sci-fi", "futuristic"]):
            base_col = np.array([28, 34, 44], dtype=np.float32)
            accent_col = np.array([90, 160, 255], dtype=np.float32)
            roughness = 0.24
            metalness = 0.80

        return base_col, accent_col, roughness, metalness

    def _bake_vertex_colors_to_uv(self, mesh: trimesh.Trimesh, res: int) -> np.ndarray | None:
        """Projects per-component vertex colors into UV texture space so multi-part asset colors survive GLB texturing."""
        if mesh is None:
            return None
        uvs = getattr(mesh.visual, "uv", None)
        vcols = mesh.metadata.get("baked_vertex_colors")
        if vcols is None and hasattr(mesh.visual, "vertex_colors") and mesh.visual.vertex_colors is not None:
            vcols = mesh.visual.vertex_colors
        if uvs is None or vcols is None or len(uvs) != len(vcols) or len(uvs) == 0:
            return None

        bake_res = min(256, res)
        gy, gx = np.mgrid[0:bake_res, 0:bake_res]
        grid_pts = np.column_stack([gx.ravel() / max(1, bake_res - 1), 1.0 - gy.ravel() / max(1, bake_res - 1)])
        tree = cKDTree(uvs)
        _, idx = tree.query(grid_pts, k=1)
        rgb = np.asarray(vcols)[:, :3][idx].reshape(bake_res, bake_res, 3).astype(np.uint8)
        baked_img = Image.fromarray(rgb, mode="RGB").filter(ImageFilter.GaussianBlur(radius=1.0))
        if bake_res != res:
            baked_img = baked_img.resize((res, res), resample=Image.Resampling.BILINEAR)
        return np.asarray(baked_img, dtype=np.float32)

    def _generate_albedo_map(self, prompt: str, mesh: trimesh.Trimesh = None) -> Image.Image:
        res = self.resolution
        base_col, accent_col, _, _ = self._analyze_palette(prompt)

        y, x = np.ogrid[:res, :res]
        center_dist = np.sqrt(((x - res / 2) / (res / 2)) ** 2 + ((y - res / 2) / (res / 2)) ** 2)
        vignette = 1.0 - np.clip(center_dist * 0.10, 0.0, 0.18)

        seed = int(hashlib.md5(prompt.encode("utf-8")).hexdigest()[:8], 16)
        rng = np.random.default_rng(seed)
        fine_noise = rng.normal(0, 5.5, (res, res, 1))
        macro_noise = rng.normal(0, 9.0, (res // 8, res // 8, 1))
        macro_img = Image.fromarray(macro_noise[:, :, 0]).resize((res, res), resample=Image.Resampling.BILINEAR)
        macro_arr = np.asarray(macro_img)[:, :, np.newaxis]

        baked_base = self._bake_vertex_colors_to_uv(mesh, res)
        if baked_base is not None:
            img_arr = baked_base + fine_noise + macro_arr * 0.45
        else:
            panel_stripe = (np.sin(y / 32.0) * 0.5 + 0.5) ** 8.0 * 18.0
            img_arr = base_col + fine_noise + macro_arr + panel_stripe

        img_arr = img_arr * vignette[:, :, np.newaxis]

        if baked_base is None and any(w in prompt.lower() for w in ["cyber", "neon", "sci-fi", "plasma"]):
            laser_lines = ((np.sin(x / 48.0) > 0.96) | (np.sin(y / 48.0) > 0.96)).astype(np.float32)
            img_arr = img_arr * (1.0 - laser_lines[:, :, np.newaxis]) + accent_col * laser_lines[:, :, np.newaxis]

        img_arr = np.clip(img_arr, 0, 255).astype(np.uint8)
        return Image.fromarray(img_arr, mode="RGB")

    def _generate_normal_map(self, prompt: str) -> Image.Image:
        res = self.resolution
        seed = int(hashlib.md5(f"norm:{prompt}".encode("utf-8")).hexdigest()[:8], 16)
        rng = np.random.default_rng(seed)

        normals = np.zeros((res, res, 3), dtype=np.float32)
        normals[:, :, 0] = 128.0
        normals[:, :, 1] = 128.0
        normals[:, :, 2] = 255.0

        bump_noise = rng.normal(0, 5.0, (res, res, 2))
        normals[:, :, :2] += bump_noise

        y, x = np.ogrid[:res, :res]
        normals[:, :, 0] += np.sin(x / 32.0) * 10.0
        normals[:, :, 1] += np.cos(y / 32.0) * 10.0

        normals = np.clip(normals, 0, 255).astype(np.uint8)
        return Image.fromarray(normals, mode="RGB").filter(ImageFilter.SMOOTH)

    def _generate_roughness_map(self, prompt: str) -> Image.Image:
        res = self.resolution
        _, _, roughness, _ = self._analyze_palette(prompt)
        base_val = int(roughness * 255.0)
        seed = int(hashlib.md5(f"rough:{prompt}".encode("utf-8")).hexdigest()[:8], 16)
        rng = np.random.default_rng(seed)

        rough_arr = np.full((res, res), base_val, dtype=np.float32)
        rough_arr = np.clip(rough_arr + rng.normal(0, 10.0, (res, res)), 15, 245).astype(np.uint8)
        return Image.fromarray(rough_arr, mode="L")

    def _generate_metalness_map(self, prompt: str) -> Image.Image:
        res = self.resolution
        _, _, _, metalness = self._analyze_palette(prompt)
        base_val = int(metalness * 255.0)
        metal_arr = np.full((res, res), base_val, dtype=np.uint8)
        return Image.fromarray(metal_arr, mode="L")

    def synthesize_pbr_maps(self, prompt: str, mesh: trimesh.Trimesh = None) -> dict[str, Image.Image]:
        return {
            "albedo": self._generate_albedo_map(prompt, mesh),
            "normal": self._generate_normal_map(prompt),
            "roughness": self._generate_roughness_map(prompt),
            "metalness": self._generate_metalness_map(prompt)
        }

    def apply_textures_to_mesh(self, mesh: trimesh.Trimesh, pbr_maps: dict[str, Image.Image]) -> trimesh.Trimesh:
        """Applies Albedo, Normal, and glTF 2.0 packed Metallic-Roughness PBRMaterial to the mesh."""
        textured = mesh.copy()
        albedo = pbr_maps["albedo"].convert("RGB")
        normal = pbr_maps["normal"].convert("RGB")
        rough_arr = np.asarray(pbr_maps["roughness"].convert("L"), dtype=np.uint8)
        metal_arr = np.asarray(pbr_maps["metalness"].convert("L"), dtype=np.uint8)

        # glTF 2.0 spec: metallicRoughnessTexture stores Roughness in G and Metalness in B
        ao_arr = np.full_like(rough_arr, 255)
        mr_rgb = np.stack([ao_arr, rough_arr, metal_arr], axis=-1)
        metallic_roughness_img = Image.fromarray(mr_rgb, mode="RGB")

        pbr_material = trimesh.visual.material.PBRMaterial(
            baseColorTexture=albedo,
            normalTexture=normal,
            metallicRoughnessTexture=metallic_roughness_img,
            metallicFactor=1.0,
            roughnessFactor=1.0,
        )

        uvs = mesh.visual.uv if hasattr(mesh.visual, "uv") and mesh.visual.uv is not None else None
        textured.visual = trimesh.visual.TextureVisuals(uv=uvs, material=pbr_material)
        return textured
