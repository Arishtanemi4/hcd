"""FastAPI routes for /api/metrics: kpis, disc, me, evolution, disparity."""
import json

from fastapi import APIRouter, Depends, HTTPException

from backend.config import DATA_DIR
from backend.scope import Scope
from backend.services.auth.dependencies import get_scope
from backend.services.metrics.service import MetricsService

router = APIRouter(prefix="/api/metrics", tags=["metrics"])

with open(DATA_DIR / "survey_schema.json", encoding="utf-8") as f:
    _schema = json.load(f)

_service = MetricsService(_schema)


@router.get("/kpis")
def get_kpis(survey_id: str, team_id: str | None = None, round: int | None = None,
             scope: Scope = Depends(get_scope)):
    return _service.kpis(scope, survey_id, team_id, round)


@router.get("/disc")
def get_disc(survey_id: str, team_id: str | None = None, round: int | None = None,
             scope: Scope = Depends(get_scope)):
    return _service.disc(scope, survey_id, team_id, round)


@router.get("/me")
def get_me(survey_id: str, scope: Scope = Depends(get_scope)):
    result = _service.me(scope, survey_id, scope.user_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Unknown user")
    return result


@router.get("/evolution")
def get_evolution(survey_id: str, team_id: str | None = None, metrics: str | None = None,
                   scope: Scope = Depends(get_scope)):
    return _service.evolution(scope, survey_id, team_id, metrics)


@router.get("/disparity")
def get_disparity(survey_id: str, metric: str, round: int | None = None,
                   scope: Scope = Depends(get_scope)):
    return _service.disparity(scope, survey_id, metric, round)
