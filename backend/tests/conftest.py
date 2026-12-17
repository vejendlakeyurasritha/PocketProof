from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))


@pytest.fixture()
def test_client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    db_file = tmp_path / "test_pocketproof.db"
    monkeypatch.setenv("POCKETPROOF_DATABASE_URL", f"sqlite:///{db_file.as_posix()}")

    from app.config import get_settings
    get_settings.cache_clear()
    settings = get_settings()
    settings.documents_dir = tmp_path / "documents"
    settings.database_dir = tmp_path / "database"
    settings.embeddings_dir = tmp_path / "embeddings"
    settings.ensure_directories()

    from app import database
    from sqlalchemy import create_engine, event
    from sqlalchemy.orm import sessionmaker

    engine = create_engine(
        f"sqlite:///{db_file.as_posix()}",
        connect_args={"check_same_thread": False},
        future=True,
    )

    @event.listens_for(engine, "connect")
    def _fk(dbapi_conn, _rec):
        cur = dbapi_conn.cursor()
        cur.execute("PRAGMA foreign_keys=ON;")
        cur.close()

    database.engine = engine
    database.SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine, future=True)

    from app.main import create_app
    app = create_app()
    with TestClient(app) as client:
        yield client
    get_settings.cache_clear()
