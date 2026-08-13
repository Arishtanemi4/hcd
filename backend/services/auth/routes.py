"""FastAPI routes for /api/auth: login and me."""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from backend.services.auth.dependencies import get_current_user
from backend.services.auth.service import AuthService

router = APIRouter(prefix="/api/auth", tags=["auth"])
_service = AuthService()


class LoginRequest(BaseModel):
    email: str
    password: str


@router.post("/login")
def login(body: LoginRequest):
    result = _service.login(body.email, body.password)
    if result is None:
        # Same message for an unknown email and a wrong password -- telling
        # them apart tells an attacker which emails are registered.
        raise HTTPException(status_code=401, detail="Invalid email or password")
    token, user = result
    return {"token": token, "user": user}


@router.get("/me")
def me(user: dict = Depends(get_current_user)):
    return user
