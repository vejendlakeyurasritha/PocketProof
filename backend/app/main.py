from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.config import get_settings
from app.database import init_db, session_scope
from app.services.demo_seeder import seed_reference_data
from app.routes import (
    collections,
    dashboard,
    documents,
    duplicates,
    evaluation,
    readiness,
    search,
    settings as settings_route,
)

settings = get_settings()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    settings.ensure_directories()
    init_db()
    with session_scope() as db:
        seed_reference_data(db)
    yield


def create_app() -> FastAPI:
    app = FastAPI(
        title="PocketProof API",
        description="Multilingual Personal Document Intelligence Platform powered by BharatGen Param 2 Embedding.",
        version="1.0.0",
        docs_url="/docs",
        redoc_url="/redoc",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(dashboard.router)
    app.include_router(documents.router)
    app.include_router(search.router)
    app.include_router(duplicates.router)
    app.include_router(readiness.router)
    app.include_router(collections.router)
    app.include_router(settings_route.router)
    app.include_router(evaluation.router)

    # Same-origin production preview & container serving if frontend/dist is built
    dist_dir = settings.project_root / "frontend" / "dist"
    if dist_dir.exists() and (dist_dir / "index.html").exists():
        assets_dir = dist_dir / "assets"
        if assets_dir.exists():
            app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="frontend-assets")

        @app.get("/{full_path:path}", include_in_schema=False)
        def serve_spa(full_path: str):
            if full_path.startswith("api/") or full_path in {"api", "docs", "redoc", "openapi.json"}:
                raise HTTPException(status_code=404, detail="Not found")
            candidate = (dist_dir / full_path).resolve()
            try:
                candidate.relative_to(dist_dir.resolve())
                if candidate.is_file():
                    return FileResponse(candidate)
            except ValueError:
                pass
            return FileResponse(dist_dir / "index.html")

    return app


app = create_app()
