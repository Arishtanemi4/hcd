"""Lets real data enter the system: the survey catalog and schema that
drive the form, and the two ways an answer becomes a row in
survey_responses.csv -- a single in-app submission and a bulk CSV upload.
A class per the backend's OOP convention, same shape as MetricsService."""
import difflib
import io
from datetime import datetime
from uuid import uuid4

import pandas as pd
from fastapi import HTTPException

from backend.config import CURRENT_ROUND, DATA_DIR
from backend.data_store import append_rows, read_table
from backend.pseudonym import pseudonymize
from backend.scope import Scope

# Which meta item carries the team for each survey -- the one identifiable
# grouping, used verbatim (never pseudonymized) as team_id on upload.
TEAM_META_KEY = {"s1": "group number", "s2": "Team"}


class SurveysService:
    def __init__(self, schema):
        self.schema = schema  # the parsed survey_schema.json dict, loaded once by routes.py

    def list_surveys(self, scope: Scope) -> list[dict]:
        """Populates the survey picker: one entry per survey with a count of
        real questions and how much data exists for it, scoped the same way
        every other endpoint narrows a team_member to their own team."""
        df = read_table("survey_responses")
        surveys = []
        for survey_id, survey in self.schema["surveys"].items():
            item_count = sum(1 for i in survey["items"] if i["type"] not in ("meta", "ignore"))
            sdf = df[df["survey_id"] == survey_id]
            if not scope.can_see_all_teams:
                sdf = sdf[sdf["team_id"] == scope.team_id]
            rounds = sorted(sdf["round"].dropna().unique().astype(int).tolist())
            surveys.append({
                "survey_id": survey_id,
                "title": survey["title"],
                "rating_model": survey["rating_model"],
                "item_count": item_count,
                "response_count": int(len(sdf)),
                "rounds": rounds,
            })
        return surveys

    def get_schema(self, survey_id: str) -> dict:
        """Drives the survey form. Items of type meta/ignore are dropped --
        they're identity/junk columns from the source spreadsheet, not
        questions -- and each remaining item is grouped under its section
        in the order the schema file already lists them."""
        survey = self.schema["surveys"][survey_id]  # KeyError -> routes.py 404
        sections = {}
        for item in survey["items"]:
            if item["type"] in ("meta", "ignore"):
                continue
            sections.setdefault(item["section"], []).append({
                "key": item["key"], "label": item["label"], "type": item["type"],
                "direction": item["direction"], "options": item.get("options"),
            })
        return {
            "survey_id": survey["survey_id"],
            "title": survey["title"],
            "rating_model": survey["rating_model"],
            "scale": survey["scale"],
            "sections": [{"name": name, "items": items} for name, items in sections.items()],
        }

    def get_teammates(self, scope: Scope) -> list[dict]:
        """The caller's own team, minus themselves -- used by the peer-rated
        (s2) form to ask "who are you rating" before showing the questions."""
        users = read_table("users")
        mates = users[(users["team_id"] == scope.team_id) & (users["user_id"] != scope.user_id)]
        return [{"user_id": r["user_id"], "name": r["name"], "email": r["email"]}
                for _, r in mates.iterrows()]

    def submit_response(self, scope: Scope, survey_id: str, subject_ref: str | None, answers: dict) -> dict:
        """Validates and stores one completed survey. The caller never gets
        to state their own subject_id/rater_id/team_id -- those are always
        derived here, from the token and (for a peer rating) the person
        they picked, so a request can't claim to be someone else."""
        survey = self.schema["surveys"][survey_id]
        items_by_key = {i["key"]: i for i in survey["items"] if i["type"] not in ("meta", "ignore")}
        scale = survey["scale"]

        # Validate every answer before writing anything, so a bad key or an
        # out-of-scale value never causes a partial append.
        for key, value in answers.items():
            item = items_by_key.get(key)
            if item is None:
                raise HTTPException(status_code=422, detail=f"Unknown item key: {key}")
            if item["type"] == "likert":
                if not (scale["min"] <= value <= scale["max"]):
                    raise HTTPException(status_code=422,
                        detail=f"{key}: value {value} is outside scale {scale['min']}-{scale['max']}")
            elif item["type"] == "categorical":
                if value not in item["options"]:
                    raise HTTPException(status_code=422, detail=f"{key}: '{value}' is not a valid option")

        user_row = self._user_row(scope.user_id)
        rater_id = pseudonymize(user_row["email"], survey_id)
        # subject_ref is who a peer rating is about; a self-report has none,
        # so the subject is the rater themselves.
        subject_id = pseudonymize(subject_ref, survey_id) if subject_ref else rater_id
        rating_type = "self" if subject_id == rater_id else "peer"

        submitted_at = datetime.now().isoformat()
        rows = []
        for key, value in answers.items():
            item = items_by_key[key]
            rows.append({
                "response_id": str(uuid4()),
                "survey_id": survey_id,
                "subject_id": subject_id,
                "rater_id": rater_id,
                "rating_type": rating_type,
                "team_id": scope.team_id,
                "round": CURRENT_ROUND,
                "submitted_at": submitted_at,
                "item_key": key,
                "value_num": value if item["type"] == "likert" else None,
                "value_text": value if item["type"] != "likert" else None,
            })
        append_rows("survey_responses", rows)
        return {"rows_added": len(rows), "round": CURRENT_ROUND}

    def _user_row(self, user_id):
        # Looks up one row in users.csv by user_id -- the caller is always a
        # real logged-in user by the time this runs, so no None case here.
        users = read_table("users")
        return users[users["user_id"] == user_id].iloc[0]

    def upload_csv(self, scope: Scope, survey_id: str, file_bytes: bytes,
                    original_filename: str, round_num: int, subject_column: str | None) -> dict:
        """Runs the full upload pipeline from DATA_MODEL.md §5: save the file
        verbatim, map its columns onto schema items, pseudonymize identities
        in memory, validate every cell against the scale, then append the
        valid ones as long-format rows. Bad cells are skipped, not the whole
        row they came from -- a partial completion is a missing cell, not a
        discarded response."""
        survey = self.schema["surveys"][survey_id]  # KeyError -> routes.py 404
        scale = survey["scale"]
        items = survey["items"]

        # 1. Save verbatim, before any parsing -- the audit trail and the
        # only place a real name is ever written to disk.
        raw_dir = DATA_DIR / "raw"
        raw_dir.mkdir(parents=True, exist_ok=True)
        raw_filename = f"{datetime.now().strftime('%Y%m%dT%H%M')}_{original_filename}"
        (raw_dir / raw_filename).write_bytes(file_bytes)
        raw_file = f"data/raw/{raw_filename}"

        # 2. Parse.
        df = pd.read_csv(io.BytesIO(file_bytes))

        # 3. Map each CSV column onto a schema item: exact match on the raw
        # header first (meta/ignore items' key IS the raw header text),
        # then on the question item's label, then a fuzzy fallback so a
        # slightly-off header (extra whitespace, a rewording) isn't treated
        # as unmapped outright.
        by_key = {item["key"]: item for item in items}
        by_label = {item["label"]: item for item in items if item["type"] not in ("meta", "ignore")}
        candidates = list(by_key.keys()) + list(by_label.keys())

        meta_columns = {}      # item key ("Rater"/"Person"/"Team"/...) -> raw header
        question_columns = {}  # raw header -> item
        ignored_columns = []
        unmapped_columns = []
        for header in df.columns:
            item = by_key.get(header) or by_label.get(header)
            if item is None:
                close = difflib.get_close_matches(header, candidates, n=1, cutoff=0.6)
                item = (by_key.get(close[0]) or by_label.get(close[0])) if close else None
            if item is None:
                unmapped_columns.append(header)
            elif item["type"] == "ignore":
                ignored_columns.append(header)
            elif item["type"] == "meta":
                meta_columns[item["key"]] = header
            else:
                question_columns[header] = item

        team_header = meta_columns.get(TEAM_META_KEY[survey_id])
        rater_header = meta_columns.get("Rater")
        person_header = meta_columns.get("Person")

        errors = []
        rows_out = []
        submitted_at = datetime.now().isoformat()

        # Phase 7: a team_member's own team always wins over whatever the
        # CSV's team meta column says -- only super_user's upload trusts the
        # file. This is what stops a non-admin from writing data under
        # another team's name.
        forced_team_id = scope.team_id if scope.role == "team_member" else None

        for idx, row in df.iterrows():
            row_num = idx + 2  # header is row 1, so the first data row is row 2 -- matches what a human sees open in a spreadsheet

            if forced_team_id is not None:
                team_id = forced_team_id
            else:
                team_id = str(row[team_header]) if team_header and pd.notna(row[team_header]) else ""

            # 4. Resolve identity, pseudonymize in memory. Raw identity
            # values never survive past this step -- never logged, never
            # written anywhere.
            if survey_id == "s2":
                rater_raw = row[rater_header] if rater_header else None
                person_raw = row[person_header] if person_header else None
                rater_id = pseudonymize(str(rater_raw), survey_id)
                subject_id = pseudonymize(str(person_raw), survey_id)
                rating_type = "peer"
            else:
                if subject_column and subject_column in df.columns and pd.notna(row[subject_column]):
                    subject_id = pseudonymize(str(row[subject_column]), survey_id)
                else:
                    # No stable identifier given for this row -- a disposable
                    # anonymous subject. Per-person evolution isn't possible
                    # for it (open assumption 4), which is the accepted cost.
                    subject_id = pseudonymize(str(uuid4()), survey_id)
                rater_id = subject_id
                rating_type = "self"

            # 5. Validate every mapped question cell against the scale.
            for header, item in question_columns.items():
                value = row[header]
                if pd.isna(value):
                    continue  # a blank cell is a missing answer, not a rejected one
                if item["type"] == "likert":
                    try:
                        num_value = float(value)
                    except (TypeError, ValueError):
                        errors.append({"row": row_num, "column": header, "reason": f"'{value}' is not a number"})
                        continue
                    if not (scale["min"] <= num_value <= scale["max"]):
                        errors.append({"row": row_num, "column": header,
                                        "reason": f"Value {num_value} is outside scale {scale['min']}-{scale['max']}"})
                        continue
                    value_num, value_text = num_value, None
                elif item["type"] == "categorical":
                    text_value = str(value)
                    if text_value not in item["options"]:
                        errors.append({"row": row_num, "column": header,
                                        "reason": f"'{text_value}' is not a valid option"})
                        continue
                    value_num, value_text = None, text_value
                else:  # text -- free text, never validated, never charted
                    value_num, value_text = None, str(value)

                # 6. This cell is valid -- melt it into one long-format row.
                rows_out.append({
                    "response_id": str(uuid4()), "survey_id": survey_id,
                    "subject_id": subject_id, "rater_id": rater_id, "rating_type": rating_type,
                    "team_id": team_id, "round": round_num, "submitted_at": submitted_at,
                    "item_key": item["key"], "value_num": value_num, "value_text": value_text,
                })

        if rows_out:
            append_rows("survey_responses", rows_out)

        return {
            "rows_added": len(rows_out),
            "rows_rejected": len(errors),
            "raw_file": raw_file,
            "ignored_columns": ignored_columns,
            "unmapped_columns": unmapped_columns,
            "errors": errors,
        }
