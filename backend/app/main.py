from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.auth.routes import router as auth_router
from app.bookings.routes import router as bookings_router
from app.clock import database_now
from app.config import Settings
from app.database import Database
from app.errors import install_error_handlers
from app.events.routes import router as events_router
from app.frontend import install_frontend


def create_app() -> FastAPI:
    settings = Settings()
    database = Database(settings)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        app.state.database = database
        app.state.settings = settings
        app.state.clock = database_now
        try:
            yield
        finally:
            database.close()

    app = FastAPI(title="Evently API", version="0.1.0", lifespan=lifespan, redirect_slashes=False)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "DELETE"],
        allow_headers=["Authorization", "Content-Type", "X-CSRF-Token"],
    )
    install_error_handlers(app)
    app.include_router(auth_router)
    app.include_router(events_router)
    app.include_router(bookings_router)

    @app.get("/health/live")
    def live() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/health/ready")
    def ready() -> JSONResponse:
        if database.is_ready():
            return JSONResponse({"status": "ready"})
        return JSONResponse({"status": "unavailable"}, status_code=503)

    if settings.frontend_directory is not None:
        install_frontend(app, settings.frontend_directory)
    return app
