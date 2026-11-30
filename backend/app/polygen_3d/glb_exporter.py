"""GLB/GLTF 2.0 binary exporter for Unreal Engine and Unity."""
from typing import Dict, Any

def export_glb_manifest(asset_id: str, face_count: int, draco_compressed: bool = True) -> Dict[str, Any]:
    return {
        "asset_id": asset_id,
        "format": "GLB",
        "gltf_version": "2.0",
        "face_count": face_count,
        "draco_compressed": draco_compressed,
        "mime_type": "model/gltf-binary",
    }
