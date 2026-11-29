"""Integration tests for Week 3 mesh & material orchestration."""
from app.polygen_3d.mesh_opt_service import optimize_and_bind_material

def test_optimize_and_bind():
    res = optimize_and_bind_material(250_000, 500_000, 10_000, "broadsword_steel")
    assert res["mesh"]["decimated_faces"] == 10_000
    assert res["material"]["name"] == "broadsword_steel"
