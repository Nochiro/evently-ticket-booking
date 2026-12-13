"""Serve only compiled public assets and known client navigation routes."""

import re
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse
from starlette.staticfiles import StaticFiles
from starlette.types import Receive, Scope, Send

CLIENT_ROUTE = re.compile(
    r"(?:login|register|bookings|events(?:/[^/.]+)?|admin(?:/new|/[^/.]+/edit)?)?"
)
CSP = (
    "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
    "img-src 'self' data:; connect-src 'self'; object-src 'none'; "
    "base-uri 'none'; form-action 'self'; frame-ancestors 'none'"
)


class VersionedAssets(StaticFiles):
    async def get_response(self, path: str, scope):
        response = await super().get_response(path, scope)
        if response.status_code in {200, 304}:
            response.headers["Cache-Control"] = (
                "public, max-age=31536000, immutable"
                if re.fullmatch(r"[^/]+-[A-Za-z0-9_-]{8,}\.[A-Za-z0-9]+", path)
                else "no-cache"
            )
        return response


def install_frontend(app: FastAPI, directory: Path) -> None:
    if not (directory / "index.html").is_file():
        raise ValueError("Compiled frontend index is missing")
    app.mount("/assets", VersionedAssets(directory=directory / "assets"), name="assets")

    @app.middleware("http")
    async def security_headers(request: Request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        return response

    original_not_found = app.router.default

    async def client_navigation(scope: Scope, receive: Receive, send: Send) -> None:
        if (
            scope["type"] == "http"
            and scope["method"] in {"GET", "HEAD"}
            and CLIENT_ROUTE.fullmatch(scope["path"][1:])
        ):
            response = FileResponse(
                directory / "index.html",
                headers={"Cache-Control": "no-cache", "Content-Security-Policy": CSP},
            )
            await response(scope, receive, send)
        else:
            await original_not_found(scope, receive, send)

    # The router invokes default only after checking real routes and method
    # mismatches, preserving API 404/405 rather than adding a catch-all route.
    app.router.default = client_navigation
