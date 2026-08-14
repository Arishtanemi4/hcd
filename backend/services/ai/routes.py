"""FastAPI routes for /api/ai: chart customization via NVIDIA NIM, and the
super_user-only debug log for diagnosing a prompt that "doesn't work"."""
import json

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from backend.config import DATA_DIR
from backend.scope import Scope
from backend.services.auth.dependencies import get_scope, require_role
from backend.services.charts.service import ChartsService
from backend.services.metrics.service import MetricsService
from backend.services.ai.digest_builder import DigestBuilder
from backend.services.ai.nim_client import NimClient
from backend.services.ai.service import AiService

router = APIRouter(prefix="/api/ai", tags=["ai"])

with open(DATA_DIR / "survey_schema.json", encoding="utf-8") as f:
    _schema = json.load(f)

# NimClient() only reads env var names at construction time -- it never
# raises, so importing this router is safe even with no key configured.
_nim = NimClient()
_charts_service = ChartsService(_schema)
_metrics_service = MetricsService(_schema)
_digest_builder = DigestBuilder(_schema, _metrics_service)
_service = AiService(_schema, _nim, _charts_service, _digest_builder)


class CustomizeRequest(BaseModel):
    prompt: str
    survey_id: str
    page: str


@router.post("/customize")
def customize(body: CustomizeRequest, scope: Scope = Depends(get_scope)):
    return _service.customize(scope, body.prompt, body.survey_id, body.page)


@router.get("/insights")
def get_insights(survey_id: str, team_id: str | None = None, round: int | None = None,
                  scope: Scope = Depends(get_scope)):
    return _service.insights(scope, survey_id, team_id, round)


@router.post("/insights/refresh")
def refresh_insights(survey_id: str, team_id: str | None = None, round: int | None = None,
                      scope: Scope = Depends(get_scope)):
    return _service.refresh_insights(scope, survey_id, team_id, round)


@router.get("/debug")
def debug(_user: dict = Depends(require_role("super_user"))):
    path = DATA_DIR / "ai_debug.log"
    if not path.exists():
        return []
    lines = path.read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines[-50:]]
