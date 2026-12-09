import os
from pathlib import Path
from pydantic import BaseModel

BASE_DIR = Path(__file__).resolve().parent.parent.parent
ENV_PATH = BASE_DIR / ".env"

if ENV_PATH.exists():
    for raw_line in ENV_PATH.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))

OUTPUTS_DIR = BASE_DIR / "outputs"
OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)


class Settings(BaseModel):
    PROJECT_NAME: str = "PolyGen API"
    VERSION: str = "1.2.0"
    API_PREFIX: str = "/api"
    OUTPUTS_DIR: Path = OUTPUTS_DIR
    CORS_ORIGINS: list[str] = [
        "http://localhost:5173",
        "http://localhost:3000",
        "http://127.0.0.1:5173",
        "http://127.0.0.1:3000",
        "*"
    ]
    DEFAULT_DECIMATION_TARGET: int = int(os.getenv("DEFAULT_DECIMATION_TARGET", "10000"))
    TEXTURE_RESOLUTION: int = int(os.getenv("TEXTURE_RESOLUTION", "1024"))
    ENABLE_GPU: bool = True
    MODEL_CACHE_DIR: Path = BASE_DIR / "weights"
    MOCK_3D_AI: bool = False
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
    EXPLODED_VIEW_MAX_SCALE: float = 2.5
    ENABLE_ANIMATION_LOOP: bool = True


settings = Settings()
