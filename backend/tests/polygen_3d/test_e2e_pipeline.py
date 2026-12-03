"""End-to-end tests for PolyGen 3D backend pipeline."""
from app.polygen_3d.e2e_pipeline import run_polygen_pipeline

def test_run_polygen_pipeline():
    res = run_polygen_pipeline("broadsword_01", 260_000, 500_000, "rusted_steel", "medieval_forge")
    assert res["export"]["format"] == "GLB"
    assert res["validation"]["passed"] is True
    assert res["hdri"]["intensity"] == 1.6
