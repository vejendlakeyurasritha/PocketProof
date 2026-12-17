from __future__ import annotations

import datetime as dt
import os
from functools import lru_cache
from pathlib import Path
from typing import List
from zoneinfo import ZoneInfo

from dotenv import dotenv_values
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[2]
ENV_PATH = PROJECT_ROOT / ".env"
if ENV_PATH.exists():
    # Read with utf-8-sig so a Windows UTF-8 BOM on the first key never hides PARAM_API_KEY
    raw_text = ENV_PATH.read_text(encoding="utf-8-sig")
    import io
    for k, v in dotenv_values(stream=io.StringIO(raw_text)).items():
        if k and v is not None:
            clean_k = k.lstrip("\ufeff").strip()
            if clean_k and not os.environ.get(clean_k):
                os.environ[clean_k] = v


class Settings(BaseSettings):
    """Application settings loaded from environment variables (backend-only)."""

    model_config = SettingsConfigDict(
        env_file=str(ENV_PATH) if ENV_PATH.exists() else None,
        env_file_encoding="utf-8-sig",
        extra="ignore",
    )

    # BharatGen Param 2 API settings (never exposed to frontend or logged)
    param_api_key: str = Field(default="", alias="PARAM_API_KEY")
    param_api_url: str = Field(default="", alias="PARAM_API_URL")
    param_model_id: str = Field(default="", alias="PARAM_MODEL_ID")

    # App runtime settings
    app_env: str = Field(default="development", alias="APP_ENV")
    app_timezone: str = Field(default=os.environ.get("APP_TZ", "Asia/Kolkata"), alias="APP_TIMEZONE")
    backend_port: int = Field(default=8000, alias="BACKEND_PORT")
    frontend_port: int = Field(default=5173, alias="FRONTEND_PORT")

    # Storage & limits
    max_file_size_mb: int = 25
    max_pdf_pages: int = 120
    chunk_max_chars: int = 900
    chunk_overlap_chars: int = 150
    param_batch_size: int = 16
    param_timeout_seconds: float = 30.0
    param_max_retries: int = 3

    # Paths
    project_root: Path = PROJECT_ROOT
    storage_dir: Path = PROJECT_ROOT / "storage"
    documents_dir: Path = PROJECT_ROOT / "storage" / "documents"
    database_dir: Path = PROJECT_ROOT / "storage" / "database"
    embeddings_dir: Path = PROJECT_ROOT / "storage" / "embeddings"
    data_dir: Path = PROJECT_ROOT / "data"
    synthetic_docs_dir: Path = PROJECT_ROOT / "data" / "synthetic_documents"
    evaluation_dir: Path = PROJECT_ROOT / "data" / "evaluation"

    @property
    def database_path(self) -> Path:
        return self.database_dir / "pocketproof.db"

    @property
    def database_url(self) -> str:
        override = os.environ.get("POCKETPROOF_DATABASE_URL")
        if override:
            return override
        return f"sqlite:///{self.database_path.as_posix()}"

    @property
    def tz(self) -> dt.tzinfo:
        try:
            return ZoneInfo(self.app_timezone)
        except Exception:
            return dt.timezone(dt.timedelta(hours=5, minutes=30), name="Asia/Kolkata")

    @property
    def allowed_origins(self) -> List[str]:
        origins = {
            f"http://localhost:{self.frontend_port}",
            f"http://127.0.0.1:{self.frontend_port}",
            f"http://localhost:{self.backend_port}",
            f"http://127.0.0.1:{self.backend_port}",
            "http://localhost:5173",
            "http://127.0.0.1:5173",
            "http://localhost:5174",
            "http://127.0.0.1:5174",
        }
        return sorted(origins)

    def ensure_directories(self) -> None:
        for directory in (
            self.storage_dir,
            self.documents_dir,
            self.database_dir,
            self.embeddings_dir,
            self.data_dir,
            self.synthetic_docs_dir,
            self.evaluation_dir,
        ):
            directory.mkdir(parents=True, exist_ok=True)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    settings = Settings()
    settings.ensure_directories()
    return settings
