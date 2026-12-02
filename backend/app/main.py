"""Main FastAPI application with modern lifespan, CORS, GZip compression, and optional SPA serving."""
from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from .config import settings
from .database import db_session, init_db
from .routers import (
    ai_capture,
    attributions,
    auth,
    costs,
    dashboard,
    employees,
    exceptions,
    imports,
    interventions,
)
from .seed import seed_demo_data

FRONTEND_DIR = Path(__file__).resolve().parent.parent.parent / "frontend"


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    if settings.auto_seed_demo:
        with db_session() as db:
            seed_demo_data(db)
    yield


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description=(
        "Production-grade MVP for Commercial Team ROI and Contribution Visibility (CRC). "
        "Unifies Finance, HR, and Commercial Operations around CFO-defensible NGP & Cash-Adjusted ROI scoring, "
        "zero-double-counting deal attribution, 3-tier cost visibility, governance interventions, and HITL AI capture."
    ),
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(GZipMiddleware, minimum_size=500)


@app.get("/api/health", tags=["System"])
def health_check():
    return {
        "status": "ok",
        "service": settings.app_name,
        "version": settings.app_version,
        "default_period": settings.default_period,
    }


app.include_router(auth.router)
app.include_router(dashboard.router)
app.include_router(employees.router)
app.include_router(attributions.router)
app.include_router(costs.router)
app.include_router(interventions.router)
app.include_router(exceptions.router)
app.include_router(imports.router)
app.include_router(ai_capture.router)


# Optional single-process SPA serving (ideal for zero-friction 12-week pilot & local preview)
if settings.serve_frontend and (FRONTEND_DIR / "index.html").exists():
    app.mount("/src", StaticFiles(directory=str(FRONTEND_DIR / "src")), name="frontend_src")

    @app.get("/", include_in_schema=False)
    def serve_spa_root():
        return FileResponse(str(FRONTEND_DIR / "index.html"))

    @app.get("/{full_path:path}", include_in_schema=False)
    def serve_spa_fallback(full_path: str):
        if full_path.startswith("api/") or full_path in ("docs", "redoc", "openapi.json"):
            return JSONResponse(status_code=404, content={"detail": "Not found"})
        candidate = FRONTEND_DIR / full_path
        if candidate.is_file() and FRONTEND_DIR in candidate.resolve().parents:
            return FileResponse(str(candidate))
        return FileResponse(str(FRONTEND_DIR / "index.html"))
