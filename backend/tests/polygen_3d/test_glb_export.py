"""Unit tests for GLB/GLTF 2.0 export pipeline."""
from app.polygen_3d.glb_exporter import export_glb_manifest

def test_export_glb_manifest():
    m = export_glb_manifest("sword_01", 10_000, True)
    assert m["format"] == "GLB"
    assert m["draco_compressed"] is True
