"""End-to-end PolyGen 3D pipeline: QEM -> PBR -> GLB -> HDRI."""
from typing import Dict, Any
from .mesh_opt_service import optimize_and_bind_material
from .glb_exporter import export_glb_manifest
from .engine_validator import validate_for_game_engine
from .hdri_lighting import get_hdri_config

def run_polygen_pipeline(asset_id: str, vertex_count: int, face_count: int, material_name: str, hdri_preset: str = "studio_soft") -> Dict[str, Any]:
    opt = optimize_and_bind_material(vertex_count, face_count, 10_000, material_name)
    glb = export_glb_manifest(asset_id, opt["mesh"]["decimated_faces"], True)
    val = validate_for_game_engine(opt["mesh"]["decimated_faces"], True, True)
    hdri = get_hdri_config(hdri_preset)
    return {"optimization": opt, "export": glb, "validation": val, "hdri": hdri}
