"""FastAPI app entrypoint. Creates the app, wires up CORS so the Vite dev
server can call it, and exposes the health check. Later phases mount more
routers here via app.include_router(...) — see PLAN.md § 4.1."""
import json
import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend import config  # noqa: F401  (import side effect: loads .env)
from backend.services.ai.routes import router as ai_router
from backend.services.auth.routes import router as auth_router
from backend.services.charts.routes import router as charts_router
from backend.services.metrics.routes import router as metrics_router
from backend.services.surveys.routes import router as surveys_router
from backend.services.teams.routes import router as teams_router

app = FastAPI(title="Human Centric Data (HCD)")

# Only the Vite dev server needs to talk to us right now.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(ai_router)
app.include_router(auth_router)
app.include_router(charts_router)
app.include_router(metrics_router)
app.include_router(surveys_router)
app.include_router(teams_router)


@app.get("/api/health")
def health():
    """Tells the frontend the backend is alive, whether the AI is
    configured, and which surveys the schema defines."""
    schema_path = config.DATA_DIR / "survey_schema.json"
    surveys = []
    if schema_path.exists():
        with open(schema_path, encoding="utf-8") as f:
            surveys = list(json.load(f)["surveys"].keys())
    return {
        "status": "ok",
        "ai_configured": bool(os.getenv("NVIDIA_API_KEY")),
        "surveys": surveys,
    }
