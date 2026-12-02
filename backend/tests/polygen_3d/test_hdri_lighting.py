"""Unit tests for HDRI environment lighting presets."""
from app.polygen_3d.hdri_lighting import get_hdri_config

def test_hdri_preset():
    cfg = get_hdri_config("medieval_forge")
    assert cfg["tone_mapping"] == "ACESFilmic"
