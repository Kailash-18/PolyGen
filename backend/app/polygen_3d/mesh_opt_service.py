"""Backend service orchestrating QEM decimation + PBR material binding."""
from typing import Dict, Any
from .qem_decimator import QEMDecimator, DecimationConfig
from .pbr_synthesizer import PBRMaterial

def optimize_and_bind_material(vertex_count: int, face_count: int, target_faces: int, material_name: str) -> Dict[str, Any]:
    dec = QEMDecimator(DecimationConfig(target_faces=target_faces))
    mesh_res = dec.decimate(vertex_count, face_count)
    mat = PBRMaterial(name=material_name)
    return {"mesh": mesh_res, "material": mat.to_dict()}
