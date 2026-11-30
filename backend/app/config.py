import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parent.parent


@dataclass(frozen=True)
class Settings:
    part_model_path: Path
    damage_model_path: Path
    device: str | None
    allow_origins: list[str]
    frontend_dist: Path
    max_files: int = 10
    max_file_mb: int = 15


def _path(name: str, default: str) -> Path:
    """Относительные пути считаются от каталога backend."""
    path = Path(os.getenv(name) or default)
    return path if path.is_absolute() else BACKEND_DIR / path


def load_settings() -> Settings:
    load_dotenv(BACKEND_DIR / ".env")
    origins = os.getenv("ALLOW_ORIGINS") or "http://localhost:5173"
    return Settings(
        part_model_path=_path("PART_MODEL_PATH", "app/models_weights/checkpoint_parts.pth"),
        damage_model_path=_path("DAMAGE_MODEL_PATH", "app/models_weights/checkpoint_damages.pth"),
        device=os.getenv("DEVICE") or None,
        allow_origins=[origin.strip() for origin in origins.split(",") if origin.strip()],
        frontend_dist=_path("FRONTEND_DIST", "../frontend/dist"),
        max_files=int(os.getenv("MAX_FILES") or 10),
        max_file_mb=int(os.getenv("MAX_FILE_MB") or 15),
    )
