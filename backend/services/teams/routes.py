"""FastAPI routes for /api/teams: list and create. Any authenticated role
may call either -- see TeamsService for why creating a team alone grants no
data visibility."""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from backend.services.auth.dependencies import get_current_user
from backend.services.teams.service import TeamsService

router = APIRouter(prefix="/api/teams", tags=["teams"])
_service = TeamsService()


class CreateTeamRequest(BaseModel):
    name: str


@router.get("")
def list_teams(_user: dict = Depends(get_current_user)):
    return _service.list_teams()


@router.post("", status_code=201)
def create_team(body: CreateTeamRequest, user: dict = Depends(get_current_user)):
    result = _service.create_team(user["user_id"], body.name)
    if result is None:
        raise HTTPException(status_code=409, detail="A team with that name already exists")
    return result
