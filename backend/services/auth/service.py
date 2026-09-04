"""Looks up users.csv, verifies a login, and turns a bearer token back into
a user. A class per the backend's OOP convention -- login() and
get_user_from_token() are the only two operations this service needs."""
from uuid import uuid4

import pandas as pd
from fastapi import HTTPException
from itsdangerous import BadSignature, SignatureExpired

from backend.config import TOKEN_MAX_AGE_SECONDS
from backend.data_store import append_rows, read_table, write_table
from backend.services.auth.security import get_serializer, hash_password, make_salt


class AuthService:
    def login(self, email, password):
        """Verifies email + password against users.csv and returns
        (token, user) on success, or None on any failure -- an unknown email
        and a wrong password look identical to the caller, on purpose."""
        users = read_table("users")
        match = users[users["email"] == email]
        if match.empty:
            return None
        row = match.iloc[0]
        if hash_password(password, row["salt"]) != row["password_pbkdf2"]:
            return None
        token = get_serializer().dumps(row["user_id"])
        return token, self._public_user(row)

    def signup(self, name, email, password, team_id):
        """Creates a new team_member account -- signup can never produce a
        stakeholder or super_user. team_id is optional as of Phase 8: given,
        it must exist in teams.csv; omitted, the row is written with "",
        the same blank a stakeholder/super_user row already carries, and the
        new account joins a team later via update_team(). Returns (token,
        user) on success, None if the email is already taken (checked
        case-insensitively), mirroring login()'s "None means a known,
        expected failure" convention."""
        if team_id:
            teams = read_table("teams")
            if teams.empty or not teams["team_id"].eq(team_id).any():
                raise HTTPException(status_code=422, detail=f"Unknown team_id '{team_id}'")
        else:
            team_id = ""
        users = read_table("users")
        if not users.empty and users["email"].str.lower().eq(email.lower()).any():
            return None
        salt = make_salt()
        row = {
            "user_id": str(uuid4()), "name": name, "email": email,
            "team_id": team_id, "role": "team_member",
            "subject_id_s1": "", "subject_id_s2": "",
            "salt": salt, "password_pbkdf2": hash_password(password, salt),
        }
        append_rows("users", [row])
        token = get_serializer().dumps(row["user_id"])
        return token, self._public_user(pd.Series(row))

    def update_team(self, user_id, team_id):
        """Joins, switches, or first-sets the caller's own team. Validates
        team_id exists in teams.csv (404 otherwise), then overwrites that
        one cell -- the same call handles a team-less user's first join and
        a later switch, since it just overwrites either way."""
        teams = read_table("teams")
        if teams.empty or not teams["team_id"].eq(team_id).any():
            raise HTTPException(status_code=404, detail="Team not found")
        users = read_table("users")
        match = users.index[users["user_id"] == user_id]
        if len(match) == 0:
            raise HTTPException(status_code=404, detail="Unknown user")
        users.loc[match, "team_id"] = team_id
        write_table("users", users)
        return self._public_user(users.loc[match[0]])

    def get_user_from_token(self, token):
        """Decodes and verifies a bearer token, then re-reads the user's
        current row so a role or team change takes effect without a
        re-login. Returns None on a bad, tampered, or expired token."""
        try:
            user_id = get_serializer().loads(token, max_age=TOKEN_MAX_AGE_SECONDS)
        except (BadSignature, SignatureExpired):
            return None
        users = read_table("users")
        match = users[users["user_id"] == user_id]
        if match.empty:
            return None
        return self._public_user(match.iloc[0])

    def _public_user(self, row):
        # team_id is blank for stakeholder/super_user rows; pandas reads a
        # blank CSV cell back as NaN, which isn't valid JSON, so normalize it
        # to "" here rather than at every caller.
        team_id = row["team_id"]
        team_id = "" if pd.isna(team_id) else team_id
        return {"user_id": row["user_id"], "name": row["name"], "email": row["email"],
                "role": row["role"], "team_id": team_id}
