"""Callway FastAPI entrypoint."""

from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .config import Settings, get_settings
from .database import init_db
from .routers import (
    auth_router,
    family_router,
    journey_router,
    routes_router,
    shops_router,
    streets_router,
    tasks_router,
)


def create_app(settings: Settings | None = None, seed_demo: bool = True) -> FastAPI:
    cfg = settings or get_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        init_db(cfg.db_path, seed_demo=seed_demo)
        yield

    app = FastAPI(
        title="Callway API",
        description="Never Miss a Task. Never Miss a Stop.",
        version="1.0.0",
        lifespan=lifespan,
    )
    app.state.settings = cfg

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.middleware("http")
    async def no_cache_static_assets(request, call_next):
        response = await call_next(request)
        if request.url.path == "/" or request.url.path.startswith("/app/"):
            response.headers["Cache-Control"] = "no-store, must-revalidate"
        return response

    app.include_router(auth_router.router)
    app.include_router(family_router.router)
    app.include_router(shops_router.router)
    app.include_router(tasks_router.router)
    app.include_router(routes_router.router)
    app.include_router(streets_router.router)
    app.include_router(journey_router.router)

    @app.get("/api/health")
    def health():
        return {"status": "ok", "app": cfg.app_name, "slogan": "Never Miss a Task. Never Miss a Stop."}

    web_dir = cfg.base_dir / "web_app"
    if web_dir.exists():
        app.mount("/app", StaticFiles(directory=str(web_dir), html=True), name="web_app")
        app.mount("/", StaticFiles(directory=str(web_dir), html=True), name="web_app_root")

    return app


app = create_app()
