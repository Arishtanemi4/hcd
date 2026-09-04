"""One-time migration: seeds teams.csv with the four teams that existed
before teams became a real, user-creatable entity (Phase 8). Adds only the
legacy ids that aren't already present, so it's safe to run again after real
teams have been created. Run manually once:
python -m backend.tools.migrate_seed_teams"""
from datetime import datetime, timezone

import pandas as pd

from backend.data_store import append_rows, read_table

LEGACY_TEAMS = {"team-a": "Team A", "team-b": "Team B", "team-c": "Team C", "team-d": "Team D"}


def main():
    df = read_table("teams")
    existing_ids = set(df["team_id"]) if not df.empty else set()
    missing = [team_id for team_id in LEGACY_TEAMS if team_id not in existing_ids]
    if not missing:
        print("All legacy teams already present in teams.csv -- nothing to migrate.")
        return
    now = datetime.now(timezone.utc).isoformat()
    rows = [{"team_id": team_id, "name": LEGACY_TEAMS[team_id], "created_by": "", "created_at": now}
            for team_id in missing]
    append_rows("teams", rows)
    print(f"Seeded {len(rows)} legacy team row(s): {', '.join(missing)}.")


if __name__ == "__main__":
    main()
