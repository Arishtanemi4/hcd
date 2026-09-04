"""Lists and creates teams. A class per the backend's OOP convention, even
though it's two small methods -- teams.csv is read/written the same way
every other flat file in this app is, via data_store.py's three functions."""
from datetime import datetime, timezone
from uuid import uuid4

from backend.data_store import append_rows, read_table


class TeamsService:
    def list_teams(self):
        """Every team, sorted by name, with a plain users.csv headcount per
        team -- a roster count, not a survey-response query, so it isn't
        subject to the k-anonymity guard."""
        teams = read_table("teams")
        if teams.empty:
            return []
        users = read_table("users")
        counts = users["team_id"].value_counts() if not users.empty else {}
        result = []
        for _, row in teams.iterrows():
            result.append({
                "team_id": row["team_id"], "name": row["name"],
                "created_at": row["created_at"],
                "member_count": int(counts.get(row["team_id"], 0)),
            })
        return sorted(result, key=lambda t: t["name"])

    def create_team(self, user_id, name):
        """Creates a team row. Any role may call this -- creating the row
        alone grants no data visibility, since every aggregate still gates
        on MIN_N over survey_responses.csv, never on teams.csv membership.
        Returns None on a case-insensitive duplicate name, mirroring
        AuthService.signup()'s "None means a known, expected failure"
        convention."""
        teams = read_table("teams")
        if not teams.empty and teams["name"].str.lower().eq(name.lower()).any():
            return None
        row = {
            "team_id": str(uuid4()), "name": name, "created_by": user_id,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        append_rows("teams", [row])
        return {"team_id": row["team_id"], "name": row["name"], "created_at": row["created_at"]}
