"""FastAPI entry point for Notice2Action India."""

from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles

from app.core.config import PROJECT_ROOT, get_settings
from app.routes.document import router as document_router

settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    version="0.2.0",
    description="Document understanding, deterministic verification, and action planning aid for Indian citizens.",
)

app.include_router(document_router)

# Allow local Vite development server to reach the API cleanly.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_dev_origin],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


@app.middleware("http")
async def add_security_headers(request: Request, call_next) -> Response:
    """Attach baseline browser security headers while preserving same-origin PDF previews."""
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "SAMEORIGIN"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    return response


@app.get("/api/health")
def health_check() -> dict[str, str]:
    """Liveness and readiness check for local dev and Cloud Run."""
    return {
        "status": "ok",
        "service": "notice2action-india",
        "gemini_configured": "yes" if bool(settings.gemini_api_key) else "no",
    }


# Serve built React static bundle when running as a single Cloud Run container.
FRONTEND_DIST_DIR = PROJECT_ROOT / "frontend" / "dist"
if FRONTEND_DIST_DIR.is_dir():
    assets_dir = FRONTEND_DIST_DIR / "assets"
    if assets_dir.is_dir():
        app.mount("/assets", StaticFiles(directory=assets_dir), name="assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    def serve_spa(full_path: str) -> FileResponse:
        requested = (FRONTEND_DIST_DIR / full_path).resolve()
        if full_path and requested.is_file() and FRONTEND_DIST_DIR in requested.parents:
            return FileResponse(requested)
        return FileResponse(FRONTEND_DIST_DIR / "index.html")
