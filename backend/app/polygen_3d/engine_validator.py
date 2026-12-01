"""Game engine compatibility validator for Unreal Engine 5 & Unity."""
from typing import Dict, Any

def validate_for_game_engine(face_count: int, has_uvs: bool, has_normals: bool, target_engine: str = "unreal") -> Dict[str, Any]:
    passed = face_count <= 50_000 and has_uvs and has_normals
    return {
        "engine": target_engine,
        "passed": passed,
        "face_count": face_count,
        "has_uvs": has_uvs,
        "has_normals": has_normals,
    }
