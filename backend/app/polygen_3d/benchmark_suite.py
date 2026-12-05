"""Performance benchmark suite for QEM decimation and GLB export."""
from typing import Dict, Any
from .e2e_pipeline import run_polygen_pipeline

def benchmark_asset_pipeline(asset_id: str = "bench_sword") -> Dict[str, Any]:
    result = run_polygen_pipeline(asset_id, 260_000, 500_000, "rusted_steel", "studio_soft")
    return {
        "asset_id": asset_id,
        "decimated_faces": result["optimization"]["mesh"]["decimated_faces"],
        "export_format": result["export"]["format"],
        "validation_passed": result["validation"]["passed"],
    }
