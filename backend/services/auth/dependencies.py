"""FastAPI dependencies every protected route hangs off: who is calling
(get_current_user), whether they may call this endpoint at all (require_role),
and what they are allowed to see (get_scope). See PLAN.md § 4.4 for why these
are two separate layers."""
from fastapi import Depends, Header, HTTPException

from backend.scope import Scope
from backend.services.auth.service import AuthService

_service = AuthService()


def get_current_user(authorization: str = Header(None)):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing bearer token")
    token = authorization.removeprefix("Bearer ")
    user = _service.get_user_from_token(token)
    if user is None:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    return user


def require_role(*roles):
    """A dependency factory: 403s unless the caller's role is one of `roles`.
    Answers "may you call this endpoint at all" -- every current metrics
    route is open to all three roles, so nothing uses this yet. It's ready
    for Phase 4's super_user-only upload route and Phase 5's ai/debug route
    to depend on unchanged."""
    def dependency(user: dict = Depends(get_current_user)):
        if user["role"] not in roles:
            raise HTTPException(status_code=403, detail="Not permitted for this role")
        return user
    return dependency


def require_team(user: dict = Depends(get_current_user)):
    """403s a team_member with no team yet. Role-gated deliberately --
    stakeholder/super_user also carry a blank team_id by existing
    convention (they're not tied to a team at all) and must not be blocked
    by this check; only a team_member is ever required to have one."""
    if user["role"] == "team_member" and not user["team_id"]:
        raise HTTPException(status_code=403, detail="You need a team before you can do this")
    return user


def get_scope(user: dict = Depends(get_current_user)) -> Scope:
    # stakeholder and super_user see and name every team; team_member is
    # boxed into their own.
    can_see_all = user["role"] in ("stakeholder", "super_user")
    return Scope(
        user_id=user["user_id"],
        role=user["role"],
        team_id=user["team_id"],
        can_see_all_teams=can_see_all,
        can_name_other_teams=can_see_all,
    )
