from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .api.scans import router as scans_router
from .config import Settings, load_settings
from .db.session import init_db, make_engine
from .retention import purge_expired_videos

# Run with: uvicorn app.main:create_app --factory


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or load_settings()
    app = FastAPI(
        title="FITOVA AI API",
        version="0.1.0",
        contact={"name": "FITOVA AI", "url": "https://fitovaai.com", "email": "support@fitovaai.com"},
        servers=[{"url": "https://api.fitovaai.com", "description": "Production (planned)"},
                 {"url": "http://localhost:8000", "description": "Local development"}],
        description="FITOVA AI by Pristine Build. Perfect Fit. Anywhere. Milestone 1/2 API: scan sessions, "
                    "consent, upload, calibration evidence, scan quality. Measurements are not produced until "
                    "the reconstruction engine is implemented and validated.",
    )
    app.state.settings = settings
    app.state.sessionmaker = init_db(make_engine(settings.database_url))
    app.include_router(scans_router)
    if settings.cors_origins:
        app.add_middleware(CORSMiddleware, allow_origins=list(settings.cors_origins), allow_credentials=False,
                           allow_methods=["GET", "POST", "PATCH", "DELETE"],
                           allow_headers=["Authorization", "Content-Type", "Idempotency-Key"])
    with app.state.sessionmaker() as db:
        if settings.dev_seed:
            if not settings.dev_auth_enabled:
                raise RuntimeError("FITOVA_DEV_SEED is only allowed in development/test")
            from .dev_seed import seed

            seed(db)
        purge_expired_videos(db, settings.storage_dir)

    @app.get("/healthz")
    def healthz():
        return {"ok": True, "env": settings.env}

    return app

