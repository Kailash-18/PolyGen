"""Unit tests for PolyGen 3D benchmark suite."""
from app.polygen_3d.benchmark_suite import benchmark_asset_pipeline

def test_benchmark_asset_pipeline():
    res = benchmark_asset_pipeline("test_sword")
    assert res["decimated_faces"] == 10_000
    assert res["validation_passed"] is True
