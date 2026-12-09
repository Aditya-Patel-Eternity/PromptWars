"""Smoke tests for the FastAPI application."""

from pathlib import Path
import sys

BACKEND_DIR = Path(__file__).resolve().parents[1] / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.main import app, health_check


def test_health_endpoint_registered_and_returns_ok() -> None:
    route_paths = {getattr(route, "path", None) for route in app.routes}
    assert "/api/health" in route_paths

    payload = health_check()
    assert payload["status"] == "ok"
    assert payload["service"] == "notice2action-india"
    assert payload["gemini_configured"] in {"yes", "no"}
