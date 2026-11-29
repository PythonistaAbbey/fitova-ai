from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    env: str
    database_url: str
    storage_dir: Path
    max_upload_bytes: int
    raw_video_retention_hours: int
    enable_pose: bool
    cors_origins: tuple[str, ...] = ()
    dev_seed: bool = False
    consent_version: str = "consent-2026-11-v0-draft"

    @property
    def dev_auth_enabled(self) -> bool:
        return self.env in ("development", "test")


def load_settings() -> Settings:
    return Settings(
        env=os.environ.get("FITOVA_ENV", "development"),
        database_url=os.environ.get("DATABASE_URL", "sqlite:///./fitova-dev.db"),
        storage_dir=Path(os.environ.get("FITOVA_STORAGE_DIR", "./.storage")),
        max_upload_bytes=int(os.environ.get("FITOVA_MAX_UPLOAD_BYTES", str(200 * 1024 * 1024))),
        raw_video_retention_hours=int(os.environ.get("FITOVA_RAW_VIDEO_RETENTION_HOURS", "72")),
        enable_pose=os.environ.get("FITOVA_ENABLE_POSE", "0") == "1",
        cors_origins=tuple(o for o in os.environ.get("FITOVA_CORS_ORIGINS", "http://localhost:3000").split(",") if o),
        dev_seed=os.environ.get("FITOVA_DEV_SEED", "0") == "1",
    )
