"""PBR Material Synthesizer for Roughness, Metalness, and Normal maps."""
from dataclasses import dataclass, asdict
from typing import Dict, Any

@dataclass
class PBRMaterial:
    name: str
    base_color: tuple[float, float, float] = (0.8, 0.8, 0.8)
    roughness: float = 0.5
    metalness: float = 0.0
    normal_scale: float = 1.0

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)
