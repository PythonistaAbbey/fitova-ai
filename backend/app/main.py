from __future__ import annotations

from fastapi import FastAPI

from .api.scans import router as scans_router
from .config import Settings, load_settings
from .db.session import init_db, make_engine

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

    @app.get("/healthz")
    def healthz():
        return {"ok": True, "env": settings.env}

    return app

