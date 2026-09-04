"""Generates reproducible synthetic users.csv and survey_responses.csv so the
dashboard has real numbers to show without waiting on real survey data or
uploads. Run with: python -m backend.tools.generate_synthetic_data"""
import hashlib
import json
import random
import secrets
import uuid
from datetime import datetime, timezone

import numpy as np
import pandas as pd

from backend.config import DATA_DIR
from backend.data_store import write_table

SEED = 42
TEAMS = {"team-a": 6, "team-b": 6, "team-c": 6, "team-d": 2}
DRIFTING_TEAM = "team-b"  # this team's cognitive load rises round over round
ROUNDS = [1, 2, 3]
ROUND_DATES = {1: "2026-02-01", 2: "2026-03-01", 3: "2026-04-01"}
PEER_MISPERCEIVE_RATE = 0.15  # chance one peer rating of a categorical item differs from the subject's "true" answer
DEMO_PASSWORD = "hcd-demo"    # shared by every synthetic account -- dev/demo login only


def hash_password(password, salt):
    """Same pbkdf2 scheme backend/services/auth/security.py verifies logins
    with -- a per-user salt is what stops two people sharing a password from
    getting the same stored hash."""
    return hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 100_000).hex()

with open(DATA_DIR / "survey_schema.json", encoding="utf-8") as f:
    SCHEMA = json.load(f)


def clip_round(value, lo, hi):
    """Rounds a continuous trait value to the nearest whole answer and keeps
    it inside the survey's scale range."""
    return int(np.clip(round(value), lo, hi))


def make_teams():
    """Builds teams.csv rows for the four legacy teams -- mirrors
    migrate_seed_teams.py's one-time migration, so a from-scratch
    regenerate produces a self-consistent teams.csv without depending on
    that separate script having been run first."""
    now = datetime.now(timezone.utc).isoformat()
    return [{"team_id": team_id, "name": "Team " + team_id.split("-")[-1].upper(),
             "created_by": "", "created_at": now} for team_id in TEAMS]


def make_team_member_ids():
    # One stable id per synthetic person, shared by both surveys, e.g. "team-a-m01".
    return {team_id: [f"{team_id}-m{i:02d}" for i in range(1, size + 1)]
            for team_id, size in TEAMS.items()}


def make_users(team_members):
    """Builds users.csv rows: one per team member, plus one stakeholder and
    one super_user (neither tied to a team). Every account gets its own
    salt and shares DEMO_PASSWORD so any of them can be used to log in."""
    rows = []
    for team_id, member_ids in team_members.items():
        for i, subject_id in enumerate(member_ids, start=1):
            salt = secrets.token_hex(16)
            rows.append({
                "user_id": str(uuid.uuid4()),
                "name": f"{team_id.replace('team-', 'Team ').upper()} Member {i}",
                "email": f"{subject_id}@example.com",
                "team_id": team_id,
                "role": "team_member",
                "subject_id_s1": subject_id,   # same synthetic id used in make_s1_rows
                "subject_id_s2": subject_id,   # and in make_s2_rows -- "the same person"
                "salt": salt,
                "password_pbkdf2": hash_password(DEMO_PASSWORD, salt),
            })

    for role, name, email in [
        ("stakeholder", "Priya Patel", "stakeholder@example.com"),
        ("super_user", "Sam Okafor", "superuser@example.com"),
    ]:
        salt = secrets.token_hex(16)
        rows.append({
            "user_id": str(uuid.uuid4()),
            "name": name,
            "email": email,
            "team_id": "",
            "role": role,
            "subject_id_s1": "",
            "subject_id_s2": "",
            "salt": salt,
            "password_pbkdf2": hash_password(DEMO_PASSWORD, salt),
        })
    return rows


def make_subject_traits(team_members):
    """Draws one set of latent psychological traits per subject, stable
    across rounds. Cognitive load is the anchor trait: productivity and
    confidence are derived from it later rather than sampled independently,
    so a high-load person mechanically comes out less productive and less
    confident -- a real correlation, not noise that happens to line up."""
    s2_items = {i["key"]: i for i in SCHEMA["surveys"]["s2"]["items"]}
    personal_style_options = s2_items["s2.personal_style"]["options"]
    culture_options = s2_items["s2.preferred_working_culture"]["options"]

    traits = {}
    for team_id, member_ids in team_members.items():
        for subject_id in member_ids:
            traits[subject_id] = {
                "team_id": team_id,
                "load": np.clip(np.random.normal(2.8, 0.7), 1, 5),
                "domain": np.clip(np.random.normal(3.3, 0.7), 1, 5),
                "teamwork": np.clip(np.random.normal(3.3, 0.6), 1, 5),
                "disc_primary": random.choice(["D", "I", "S", "C"]),
                "personal_style_true": random.choice(personal_style_options),
                "culture_true": random.choice(culture_options),
                "ai_anxiety_base": np.clip(np.random.normal(5.0, 1.8), 1, 10),
                "ai_knowledge": np.clip(np.random.normal(5.5, 1.8), 1, 10),
                "ai_business_usage": np.clip(np.random.normal(5.0, 1.8), 1, 10),
                "ai_training": np.clip(np.random.normal(4.5, 1.8), 1, 10),
                "ai_experiment": np.clip(np.random.normal(5.0, 1.8), 1, 10),
                "ai_career_importance": np.clip(np.random.normal(6.0, 1.8), 1, 10),
            }
    return traits


def make_row(survey_id, subject_id, rater_id, rating_type, team_id, round_num, submitted_at, item_key, value_num, value_text):
    return {
        "response_id": str(uuid.uuid4()),
        "survey_id": survey_id,
        "subject_id": subject_id,
        "rater_id": rater_id,
        "rating_type": rating_type,
        "team_id": team_id,
        "round": round_num,
        "submitted_at": submitted_at,
        "item_key": item_key,
        "value_num": value_num,
        "value_text": value_text,
    }


def s1_round_traits(base, round_num):
    """Cognitive load drifts upward round over round for the drifting team
    only; every other team stays flat aside from small jitter."""
    drift = (round_num - 1) * 0.5 if base["team_id"] == DRIFTING_TEAM else 0.0
    load = np.clip(base["load"] + drift + np.random.normal(0, 0.15), 1, 5)
    domain = np.clip(base["domain"] + np.random.normal(0, 0.15), 1, 5)
    teamwork = np.clip(base["teamwork"] - drift * 0.3 + np.random.normal(0, 0.15), 1, 5)
    confidence = np.clip(4.3 - 0.55 * load + np.random.normal(0, 0.2), 1, 5)
    productivity = np.clip(4.4 - 0.5 * load + np.random.normal(0, 0.2), 1, 5)
    return {"load": load, "domain": domain, "teamwork": teamwork,
            "confidence": confidence, "productivity": productivity}


def make_s1_rows(team_members, traits):
    items = [i for i in SCHEMA["surveys"]["s1"]["items"] if i["type"] == "likert"]
    scale = SCHEMA["surveys"]["s1"]["scale"]
    rows = []
    for team_id, member_ids in team_members.items():
        for subject_id in member_ids:
            base = traits[subject_id]
            for round_num in ROUNDS:
                rt = s1_round_traits(base, round_num)
                submitted_at = f"{ROUND_DATES[round_num]}T09:00:00"
                for item in items:
                    key = item["key"]
                    if key == "s1.domain_knowledge":
                        center = rt["domain"]
                    elif key == "s1.teamwork_collaboration":
                        center = rt["teamwork"]
                    elif key == "s1.cognitive_load":
                        center = rt["load"]
                    elif key == "s1.problem_solving_confidence":
                        center = rt["confidence"]
                    elif key == "s1.overall_productivity":
                        center = rt["productivity"]
                    else:  # the 8 DISC-paired Working Style items
                        dim = item["disc_dimension"]
                        center = 4.0 if dim == base["disc_primary"] else 2.6
                    value = clip_round(center + np.random.normal(0, 0.35), scale["min"], scale["max"])
                    rows.append(make_row("s1", subject_id, subject_id, "self", team_id,
                                          round_num, submitted_at, key, value, None))
    return rows


def s2_round_centers(base, round_num):
    """The subject's "true" value per s2 item for this round, before any
    individual rater's noise is added. Reuses the same underlying load/team
    dynamics as s1 (rescaled onto the 1-10 range) so the two surveys tell a
    consistent story about the same synthetic people."""
    load10_base = 1 + (base["load"] - 1) * 9 / 4
    teamwork10_base = 1 + (base["teamwork"] - 1) * 9 / 4
    drift10 = (round_num - 1) * 1.0 if base["team_id"] == DRIFTING_TEAM else 0.0

    load10 = np.clip(load10_base + drift10 + np.random.normal(0, 0.3), 1, 10)
    teamwork10 = np.clip(teamwork10_base - drift10 * 0.4 + np.random.normal(0, 0.3), 1, 10)

    return {
        "s2.wellbeing": np.clip(9.3 - 0.55 * load10, 1, 10),
        "s2.team_access": teamwork10,
        "s2.productivity": np.clip(9.2 - 0.5 * load10, 1, 10),
        "s2.balance": np.clip(9.0 - 0.5 * load10, 1, 10),
        "s2.cognitive_load": load10,
        "s2.capacity": teamwork10,
        "s2.capability": teamwork10,
        "s2.collaboration": teamwork10,
        "s2.safe_challenge": np.clip(teamwork10 - drift10 * 0.3, 1, 10),
        "s2.ai_anxiety": np.clip(base["ai_anxiety_base"] + 0.3 * (load10 - 5), 1, 10),
        "s2.ai_knowledge": base["ai_knowledge"],
        "s2.ai_business_usage": base["ai_business_usage"],
        "s2.ai_training": base["ai_training"],
        "s2.ai_experiment": base["ai_experiment"],
        "s2.ai_career_importance": base["ai_career_importance"],
    }


def make_s2_rows(team_members, traits):
    """Peer-rated: every member rates every other member on their team, each
    round, on every s2 item."""
    likert_keys = [i["key"] for i in SCHEMA["surveys"]["s2"]["items"] if i["type"] == "likert"]
    cat_items = [i for i in SCHEMA["surveys"]["s2"]["items"] if i["type"] == "categorical"]
    scale = SCHEMA["surveys"]["s2"]["scale"]
    rows = []
    for team_id, member_ids in team_members.items():
        for round_num in ROUNDS:
            submitted_at = f"{ROUND_DATES[round_num]}T14:00:00"
            # Computed once per subject per round, then shared by every rater of that subject.
            subject_centers = {sid: s2_round_centers(traits[sid], round_num) for sid in member_ids}
            for subject_id in member_ids:
                centers = subject_centers[subject_id]
                base = traits[subject_id]
                for rater_id in member_ids:
                    if rater_id == subject_id:
                        continue
                    for key in likert_keys:
                        value = clip_round(centers[key] + np.random.normal(0, 0.8), scale["min"], scale["max"])
                        rows.append(make_row("s2", subject_id, rater_id, "peer", team_id,
                                              round_num, submitted_at, key, value, None))
                    for item in cat_items:
                        true_val = (base["personal_style_true"] if item["key"] == "s2.personal_style"
                                    else base["culture_true"])
                        observed = true_val if random.random() >= PEER_MISPERCEIVE_RATE else random.choice(item["options"])
                        rows.append(make_row("s2", subject_id, rater_id, "peer", team_id,
                                              round_num, submitted_at, item["key"], None, observed))
    return rows


def main():
    random.seed(SEED)
    np.random.seed(SEED)

    teams = make_teams()
    team_members = make_team_member_ids()
    users = make_users(team_members)
    traits = make_subject_traits(team_members)
    rows = make_s1_rows(team_members, traits) + make_s2_rows(team_members, traits)

    write_table("teams", pd.DataFrame(teams))
    write_table("users", pd.DataFrame(users))
    write_table("survey_responses", pd.DataFrame(rows))
    print(f"Wrote {len(teams)} teams, {len(users)} users, and {len(rows)} response rows.")
    print(f"Demo login password for every account: {DEMO_PASSWORD}")


if __name__ == "__main__":
    main()
