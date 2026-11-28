"""Tangent-space normal map baker from high-poly to decimated 10k mesh."""
from typing import Dict, Any

def bake_normal_map(high_poly_faces: int, low_poly_faces: int, resolution: int = 2048) -> Dict[str, Any]:
    return {
        "high_poly_faces": high_poly_faces,
        "low_poly_faces": low_poly_faces,
        "resolution": resolution,
        "format": "PNG_16BIT",
        "tangent_space": True,
    }
