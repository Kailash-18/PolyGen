"""
Stage 4: Multi-Format Asset Packaging & Serialization Engine (GLB / GLTF / OBJ)
"""

import base64
import json
from pathlib import Path
import trimesh
from PIL import Image


class AssetExporter:
    def __init__(self, output_root: Path):
        self.output_root = Path(output_root)
        self.output_root.mkdir(parents=True, exist_ok=True)

    def _export_self_contained_gltf(self, mesh: trimesh.Trimesh) -> bytes:
        """Exports a standard glTF 2.0 JSON file with base64-embedded buffers & textures so it is portable in game engines."""
        gltf_files = trimesh.exchange.gltf.export_gltf(mesh)
        if "model.gltf" not in gltf_files:
            return b"{}"

        gltf_json = json.loads(gltf_files["model.gltf"].decode("utf-8"))

        for buf in gltf_json.get("buffers", []):
            uri = buf.get("uri")
            if uri and uri in gltf_files:
                b64 = base64.b64encode(gltf_files[uri]).decode("ascii")
                buf["uri"] = f"data:application/octet-stream;base64,{b64}"

        for img in gltf_json.get("images", []):
            uri = img.get("uri")
            if uri and uri in gltf_files:
                mime = "image/jpeg" if uri.lower().endswith((".jpg", ".jpeg")) else "image/png"
                b64 = base64.b64encode(gltf_files[uri]).decode("ascii")
                img["uri"] = f"data:{mime};base64,{b64}"

        return json.dumps(gltf_json, indent=2).encode("utf-8")

    def export_asset(self, mesh: trimesh.Trimesh, model_id: str, pbr_maps: dict[str, Image.Image] = None) -> dict:
        model_dir = self.output_root / model_id
        model_dir.mkdir(parents=True, exist_ok=True)

        glb_path = model_dir / f"{model_id}.glb"
        glb_bytes = trimesh.exchange.gltf.export_glb(mesh)
        glb_path.write_bytes(glb_bytes)

        gltf_path = model_dir / f"{model_id}.gltf"
        gltf_bytes = self._export_self_contained_gltf(mesh)
        gltf_path.write_bytes(gltf_bytes)

        obj_path = model_dir / f"{model_id}.obj"
        obj_content = trimesh.exchange.obj.export_obj(mesh)
        obj_path.write_text(obj_content, encoding="utf-8")

        if pbr_maps:
            for map_name, img in pbr_maps.items():
                img.save(model_dir / f"{map_name}.png", "PNG")

        return {
            "model_id": model_id,
            "directory": str(model_dir),
            "glb_path": str(glb_path),
            "gltf_path": str(gltf_path),
            "obj_path": str(obj_path),
            "glb_url": f"/outputs/{model_id}/{model_id}.glb",
            "gltf_url": f"/outputs/{model_id}/{model_id}.gltf",
            "obj_url": f"/outputs/{model_id}/{model_id}.obj",
            "glb_size_bytes": len(glb_bytes),
            "gltf_size_bytes": len(gltf_bytes),
            "obj_size_bytes": len(obj_content)
        }

    def save_metadata(self, model_id: str, metadata: dict) -> Path:
        meta_path = self.output_root / model_id / "metadata.json"
        with open(meta_path, "w", encoding="utf-8") as f:
            json.dump(metadata, f, indent=2)
        return meta_path
