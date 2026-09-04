"""FastAPI routes for /api/surveys: catalog, schema, teammates, response
submission, and (added once the pipeline is built) CSV upload."""
import json

from fastapi import APIRouter, Depends, Form, HTTPException, UploadFile
from pydantic import BaseModel

from backend.config import DATA_DIR
from backend.scope import Scope
from backend.services.auth.dependencies import get_scope, require_role, require_team
from backend.services.surveys.service import SurveysService

router = APIRouter(prefix="/api/surveys", tags=["surveys"])

with open(DATA_DIR / "survey_schema.json", encoding="utf-8") as f:
    _schema = json.load(f)

_service = SurveysService(_schema)


class SubmitResponseRequest(BaseModel):
    subject_ref: str | None = None
    answers: dict[str, float | str]


@router.get("")
def list_surveys(scope: Scope = Depends(get_scope)):
    return _service.list_surveys(scope)


@router.get("/{survey_id}/schema")
def get_schema(survey_id: str):
    try:
        return _service.get_schema(survey_id)
    except KeyError:
        raise HTTPException(status_code=404, detail="Unknown survey")


@router.get("/{survey_id}/teammates")
def get_teammates(survey_id: str, scope: Scope = Depends(get_scope)):
    return _service.get_teammates(scope)


@router.post("/{survey_id}/responses", status_code=201)
def submit_response(survey_id: str, body: SubmitResponseRequest, scope: Scope = Depends(get_scope),
                     _team: dict = Depends(require_team)):
    return _service.submit_response(scope, survey_id, body.subject_ref, body.answers)


@router.post("/{survey_id}/upload")
async def upload_csv(survey_id: str, file: UploadFile, round: int = Form(...),
                      subject_column: str | None = Form(None),
                      scope: Scope = Depends(get_scope),
                      _user: dict = Depends(require_role("team_member", "super_user")),
                      _team: dict = Depends(require_team)):
    contents = await file.read()
    try:
        return _service.upload_csv(scope, survey_id, contents, file.filename, round, subject_column)
    except KeyError:
        raise HTTPException(status_code=404, detail="Unknown survey")
