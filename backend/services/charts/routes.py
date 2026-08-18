"""FastAPI routes for /api/charts: resolving a spec into chart data, and
saving/listing/deleting the charts a user has added to their dashboard."""
import json

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from backend.config import DATA_DIR
from backend.chart_spec import ChartSpec
from backend.scope import Scope
from backend.services.auth.dependencies import get_scope
from backend.services.charts.service import ChartsService

router = APIRouter(prefix="/api/charts", tags=["charts"])

with open(DATA_DIR / "survey_schema.json", encoding="utf-8") as f:
    _schema = json.load(f)

_service = ChartsService(_schema)


class SaveChartRequest(BaseModel):
    survey_id: str
    page: str
    title: str
    spec: ChartSpec
    source_prompt: str | None = None


class ReorderChartsRequest(BaseModel):
    survey_id: str
    page: str
    chart_ids: list[str]


@router.post("/resolve")
def resolve_chart(spec: ChartSpec, scope: Scope = Depends(get_scope)):
    try:
        return _service.resolve(scope, spec)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))


@router.get("")
def list_charts(survey_id: str, page: str | None = None, scope: Scope = Depends(get_scope)):
    return _service.list_charts(scope, survey_id, page)


@router.post("")
def save_chart(body: SaveChartRequest, scope: Scope = Depends(get_scope)):
    return _service.save_chart(scope, body.survey_id, body.page, body.title, body.spec, body.source_prompt)


@router.patch("/reorder")
def reorder_charts(body: ReorderChartsRequest, scope: Scope = Depends(get_scope)):
    result = _service.reorder_charts(scope, body.survey_id, body.page, body.chart_ids)
    if result == "mismatch":
        raise HTTPException(status_code=400,
            detail="chart_ids does not match your existing charts for this survey and page")
    return {"reordered": True}


@router.delete("/{chart_id}")
def delete_chart(chart_id: str, scope: Scope = Depends(get_scope)):
    result = _service.delete_chart(scope, chart_id)
    if result == "not_found":
        raise HTTPException(status_code=404, detail="Unknown chart")
    if result == "forbidden":
        raise HTTPException(status_code=403, detail="Not permitted to delete this chart")
    return {"deleted": True}
