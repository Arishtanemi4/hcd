"""Looks up users.csv, verifies a login, and turns a bearer token back into
a user. A class per the backend's OOP convention -- login() and
get_user_from_token() are the only two operations this service needs."""
import pandas as pd
from itsdangerous import BadSignature, SignatureExpired

from backend.config import TOKEN_MAX_AGE_SECONDS
from backend.data_store import read_table
from backend.services.auth.security import get_serializer, hash_password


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
        return {"user_id": row["user_id"], "name": row["name"],
                "role": row["role"], "team_id": team_id}
