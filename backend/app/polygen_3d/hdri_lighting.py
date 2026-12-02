"""HDRI environment map configuration for realistic Three.js PBR lighting."""
from typing import Dict, Any

HDRI_PRESETS = {
    "studio_soft": {"intensity": 1.2, "exposure": 1.0, "tone_mapping": "ACESFilmic"},
    "medieval_forge": {"intensity": 1.6, "exposure": 1.15, "tone_mapping": "ACESFilmic"},
    "outdoor_daylight": {"intensity": 1.0, "exposure": 0.95, "tone_mapping": "AgX"},
}

def get_hdri_config(preset: str) -> Dict[str, Any]:
    return HDRI_PRESETS.get(preset, HDRI_PRESETS["studio_soft"])
