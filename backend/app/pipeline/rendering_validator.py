"""
Week 3 Rendering & Asset Output Validator.
Validates GLB binary headers, glTF 2.0 JSON structure, Wavefront OBJ UV records,
and 4-map PBR texture atlases (Albedo, Normal, Roughness, Metalness).
"""

from pathlib import Path
from typing import Dict, Any, List
import json
import struct
from PIL import Image


class RenderingValidationEngine:
    """Verifies exported 3D assets and PBR texture maps are complete and engine-loadable."""

    GLTF_MAGIC = 0x46546C67

    @classmethod
    def validate_glb_bytes(cls, data: bytes) -> Dict[str, Any]:
        if len(data) < 12:
            return {"valid": False, "reason": "glb_too_small", "byte_length": len(data)}
        magic, version, length = struct.unpack("<III", data[:12])
        valid = magic == cls.GLTF_MAGIC and version == 2 and length == len(data)
        return {
            "valid": valid,
            "version": int(version),
            "declared_length": int(length),
            "byte_length": len(data),
        }

    @classmethod
    def validate_asset_directory(
        cls,
        model_dir: Path,
        model_id: str,
        required_maps: List[str] | None = None,
    ) -> Dict[str, Any]:
        model_dir = Path(model_dir)
        maps = required_maps or ["albedo", "normal", "roughness", "metalness"]

        glb_path = model_dir / f"{model_id}.glb"
        gltf_path = model_dir / f"{model_id}.gltf"
        obj_path = model_dir / f"{model_id}.obj"

        glb_check = cls.validate_glb_bytes(glb_path.read_bytes()) if glb_path.exists() else {"valid": False}
        gltf_valid = False
        if gltf_path.exists():
            try:
                parsed = json.loads(gltf_path.read_text(encoding="utf-8"))
                gltf_valid = "asset" in parsed and "meshes" in parsed and "buffers" in parsed
            except Exception:
                gltf_valid = False

        obj_has_uvs = False
        if obj_path.exists():
            text = obj_path.read_text(encoding="utf-8", errors="ignore")
            obj_has_uvs = ("\nv " in text or text.startswith("v ")) and ("\nvt " in text)

        map_sizes: Dict[str, List[int]] = {}
        for m in maps:
            mp = model_dir / f"{m}.png"
            if mp.exists():
                with Image.open(mp) as im:
                    map_sizes[m] = [im.width, im.height]

        all_maps_present = len(map_sizes) == len(maps)
        passed = bool(glb_check.get("valid")) and obj_has_uvs and all_maps_present
        return {
            "passed": passed,
            "glb": glb_check,
            "gltf_valid": gltf_valid,
            "obj_has_uvs": obj_has_uvs,
            "pbr_map_sizes": map_sizes,
        }
