"""AI-driven roughness and metalness map estimator from prompt semantics."""
from typing import Dict

PRESETS = {
    "rusted": {"roughness": 0.85, "metalness": 0.65},
    "polished_metal": {"roughness": 0.15, "metalness": 0.95},
    "sapphire": {"roughness": 0.08, "metalness": 0.0},
    "wood": {"roughness": 0.72, "metalness": 0.0},
}

def estimate_pbr_from_keyword(keyword: str) -> Dict[str, float]:
    return PRESETS.get(keyword.lower(), {"roughness": 0.5, "metalness": 0.0})
