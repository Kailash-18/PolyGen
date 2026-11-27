"""Multi-level LOD (Level of Detail) generator for game-ready meshes."""
from typing import List, Dict, Any
from .qem_decimator import QEMDecimator, DecimationConfig

def generate_lod_chain(vertex_count: int, face_count: int, levels: List[int] | None = None) -> List[Dict[str, Any]]:
    targets = levels or [10_000, 5_000, 1_500]
    chain = []
    for idx, target in enumerate(targets):
        dec = QEMDecimator(DecimationConfig(target_faces=target))
        res = dec.decimate(vertex_count, face_count)
        res["lod_level"] = idx
        chain.append(res)
    return chain
