"""Mesh geometry statistics and bounding box calculator."""
from typing import List, Tuple, Dict, Any

def compute_bounds(vertices: List[Tuple[float, float, float]]) -> Dict[str, Any]:
    if not vertices:
        return {"min": [0.0, 0.0, 0.0], "max": [0.0, 0.0, 0.0], "extent": [0.0, 0.0, 0.0]}
    xs = [v[0] for v in vertices]
    ys = [v[1] for v in vertices]
    zs = [v[2] for v in vertices]
    mn = [min(xs), min(ys), min(zs)]
    mx = [max(xs), max(ys), max(zs)]
    return {"min": mn, "max": mx, "extent": [mx[i] - mn[i] for i in range(3)]}
