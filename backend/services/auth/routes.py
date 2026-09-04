"""FastAPI routes for /api/auth: login and me."""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from backend.services.auth.dependencies import get_current_user, require_role
from backend.services.auth.service import AuthService

router = APIRouter(prefix="/api/auth", tags=["auth"])
_service = AuthService()


class LoginRequest(BaseModel):
    email: str
    password: str


class SignupRequest(BaseModel):
    name: str
    email: str
    password: str
    team_id: str | None = None


class UpdateTeamRequest(BaseModel):
    team_id: str


@router.post("/login")
def login(body: LoginRequest):
    result = _service.login(body.email, body.password)
    if result is None:
        # Same message for an unknown email and a wrong password -- telling
        # them apart tells an attacker which emails are registered.
        raise HTTPException(status_code=401, detail="Invalid email or password")
    token, user = result
    return {"token": token, "user": user}


@router.post("/signup", status_code=201)
def signup(body: SignupRequest):
    result = _service.signup(body.name, body.email, body.password, body.team_id)
    if result is None:
        raise HTTPException(status_code=409, detail="An account with that email already exists")
    token, user = result
    return {"token": token, "user": user}


@router.get("/me")
def me(user: dict = Depends(get_current_user)):
    return user


@router.patch("/me/team")
def update_my_team(body: UpdateTeamRequest, user: dict = Depends(require_role("team_member"))):
    # Same bare user-object shape as GET /me, so AuthContext can set(user)
    # straight from the response with no re-login and no unwrapping.
    return _service.update_team(user["user_id"], body.team_id)
