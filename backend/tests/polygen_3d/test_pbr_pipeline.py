"""Unit tests for PBR material synthesis and normal baking."""
from app.polygen_3d.pbr_synthesizer import PBRMaterial
from app.polygen_3d.normal_map_baker import bake_normal_map
from app.polygen_3d.roughness_estimator import estimate_pbr_from_keyword

def test_pbr_material_dict():
    mat = PBRMaterial(name="rusted_steel", roughness=0.8, metalness=0.7)
    d = mat.to_dict()
    assert d["roughness"] == 0.8
    assert d["metalness"] == 0.7

def test_bake_normal_map():
    res = bake_normal_map(500_000, 10_000, 2048)
    assert res["tangent_space"] is True
    assert res["resolution"] == 2048

def test_estimate_pbr():
    assert estimate_pbr_from_keyword("sapphire")["roughness"] == 0.08
