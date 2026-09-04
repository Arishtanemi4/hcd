"""Computes dashboard metrics from the long-format response table. A class
per the backend's OOP convention -- kpis(), disc(), me(), evolution(), and
disparity() all live here."""
from backend.config import DISPARITY_THRESHOLD, MIN_N, MIN_RATERS
from backend.data_store import read_table
from backend.scope import Scope

# Which schema items populate the KPI cards, in display order. A presentation
# decision, kept here rather than as an extra field on every schema item.
KPI_ITEMS = {
    "s1": ["s1.domain_knowledge", "s1.teamwork_collaboration", "s1.cognitive_load",
           "s1.problem_solving_confidence", "s1.overall_productivity"],
    "s2": ["s2.wellbeing", "s2.productivity", "s2.balance", "s2.cognitive_load", "s2.collaboration"],
}

# Which two items make up each DISC dimension. Order is also the tie-break
# order for primary_style, since the source data doesn't specify one.
DISC_ITEM_PAIRS = {
    "D": ["s1.style_take_charge", "s1.style_challenge_directly"],
    "I": ["s1.style_persuade_rally", "s1.style_brainstorm_aloud"],
    "S": ["s1.style_prioritize_harmony", "s1.style_prefer_steady"],
    "C": ["s1.style_focus_accuracy", "s1.style_data_before_deciding"],
}
DISC_DIMENSIONS = ["D", "I", "S", "C"]
DISC_CAVEAT = ("Indicative only — two items per dimension is a thin instrument, "
               "not a validated DISC assessment.")


class MetricsService:
    def __init__(self, schema):
        self.schema = schema  # the parsed survey_schema.json dict, loaded once by routes.py

    def _normalize(self, raw, scale):
        # Rescales a raw answer onto 0-100 so a 1-5 item and a 1-10 item can share an axis.
        return (raw - scale["min"]) / (scale["max"] - scale["min"]) * 100

    def kpis(self, scope: Scope, survey_id: str, team_id: str | None = None, round_param: int | None = None):
        """Mean 0-100 value of each KPI item for the latest round present in
        the filtered data, plus the delta from the previous round present in
        that same filtered set. scope is accepted but not yet enforced --
        Phase 3 narrows this without changing the signature."""
        df = read_table("survey_responses")
        df = df[df["survey_id"] == survey_id]
        # A team_member can't widen past their own team even by passing a
        # different team_id -- stakeholder/super_user may filter freely.
        # The team_member branch filters unconditionally, even to "" (a
        # team-less member), which correctly matches zero rows -- only the
        # can_see_all_teams branch may skip the filter on a falsy value,
        # which is the legitimate "no team_id given" case.
        if scope.can_see_all_teams:
            effective_team_id = team_id
            if effective_team_id:
                df = df[df["team_id"] == effective_team_id]
        else:
            effective_team_id = scope.team_id
            df = df[df["team_id"] == effective_team_id]

        scale = self.schema["surveys"][survey_id]["scale"]
        item_keys = KPI_ITEMS[survey_id]
        items_by_key = {i["key"]: i for i in self.schema["surveys"][survey_id]["items"]}
        df = df[df["item_key"].isin(item_keys)]

        if round_param is not None:
            latest_round = round_param
            df = df[df["round"] == latest_round]
        elif df.empty:
            latest_round = None
        else:
            latest_round = int(df["round"].max())
            df = df[df["round"] == latest_round]

        # k-anonymity guard, applied last, after all filtering. "n" is
        # respondent count (distinct subjects), not item-row count -- a
        # scope with data but too few respondents is suppressed entirely.
        # A scope with no data at all yet is a different state ("empty",
        # not "suppressed") and falls through to the null-metrics case below.
        if latest_round is not None:
            n = int(df["subject_id"].nunique())
            if n < MIN_N:
                return {"round": latest_round, "suppressed": True,
                        "reason": f"Fewer than {MIN_N} responses in this group", "n": n}
        else:
            n = 0

        metrics = []
        for key in item_keys:  # fixed display order, not data order
            item = items_by_key[key]
            item_df = df[df["item_key"] == key]
            if item_df.empty or latest_round is None:
                metrics.append({"key": key, "label": item["label"], "value": None,
                                 "n": 0, "delta_vs_previous_round": None, "direction": item["direction"]})
                continue
            value = round(self._normalize(item_df["value_num"], scale).mean(), 1)
            metrics.append({
                "key": key, "label": item["label"], "value": value,
                "n": int(item_df["value_num"].count()),
                "delta_vs_previous_round": self._delta(survey_id, key, effective_team_id, latest_round, scale, value),
                "direction": item["direction"],
            })

        return {"round": latest_round, "n": n, "metrics": metrics}

    def _delta(self, survey_id, key, team_id, latest_round, scale, current_value):
        # Compares against the previous round actually present in the data
        # (not latest_round - 1), so a skipped round doesn't silently compare
        # against nothing.
        df = read_table("survey_responses")
        df = df[(df["survey_id"] == survey_id) & (df["item_key"] == key) & (df["round"] < latest_round)]
        # team_id here is always kpis()'s already-resolved effective_team_id
        # -- "" only ever reaches this branch for a team-less team_member,
        # where it correctly narrows to nothing rather than being skipped.
        if team_id is not None:
            df = df[df["team_id"] == team_id]
        if df.empty:
            return None
        prev_round = int(df["round"].max())
        prev_mean = self._normalize(df[df["round"] == prev_round]["value_num"], scale).mean()
        return round(current_value - prev_mean, 1)

    def disc(self, scope: Scope, survey_id: str, team_id: str | None = None, round_param: int | None = None):
        """Team DISC profile: each subject's own D/I/S/C score is computed
        first, then those per-subject scores are averaged for the team --
        never average the raw items directly, so a subject who skipped one
        item still contributes correctly."""
        items_by_key = {i["key"]: i for i in self.schema["surveys"][survey_id]["items"]}
        disc_keys = [k for pair in DISC_ITEM_PAIRS.values() for k in pair]
        if not any(k in items_by_key for k in disc_keys):
            return {"available": False, "reason": "DISC is not collected in this survey"}

        df = read_table("survey_responses")
        df = df[(df["survey_id"] == survey_id) & (df["item_key"].isin(disc_keys))]
        if scope.can_see_all_teams:
            if team_id:
                df = df[df["team_id"] == team_id]
        else:
            df = df[df["team_id"] == scope.team_id]

        if round_param is not None:
            df = df[df["round"] == round_param]
        elif not df.empty:
            df = df[df["round"] == int(df["round"].max())]

        scale = self.schema["surveys"][survey_id]["scale"]
        subject_scores = self._disc_subject_scores(df, scale)
        n = len(subject_scores)
        if n < MIN_N:
            return {"suppressed": True, "reason": f"Fewer than {MIN_N} responses in this group", "n": n}

        dims = {dim: round(sum(s[dim] for s in subject_scores.values()) / n, 1) for dim in DISC_DIMENSIONS}
        total = sum(dims.values())
        shares = {dim: round(dims[dim] / total * 100, 1) for dim in DISC_DIMENSIONS} if total else \
                 {dim: 0.0 for dim in DISC_DIMENSIONS}
        return {"available": True, "n": n, "dimensions": dims, "shares": shares,
                "primary_style": self._primary_style(dims), "caveat": DISC_CAVEAT}

    def _disc_subject_scores(self, df, scale):
        # Normalizes every DISC item onto 0-100, then averages the two items
        # in each dimension per subject -- pandas' mean() skips NaN, so a
        # subject who skipped one item of a pair still gets a valid score
        # from the other.
        df = df.copy()
        df["value_norm"] = self._normalize(df["value_num"], scale)
        scores = {}
        for subject_id, sub_df in df.groupby("subject_id"):
            by_item = sub_df.groupby("item_key")["value_norm"].mean()
            scores[subject_id] = {dim: by_item.reindex(keys).mean() for dim, keys in DISC_ITEM_PAIRS.items()}
        return scores

    def _primary_style(self, dims):
        # argmax over D/I/S/C in that fixed order; ties join with a slash
        # ("D/C") rather than picking arbitrarily.
        best = max(dims.values())
        return "/".join(dim for dim in DISC_DIMENSIONS if dims[dim] == best)

    def me(self, scope: Scope, survey_id: str, as_user_id: str):
        """Returns the temporarily-picked user's own data. Phase 2 has no
        auth, so the caller passes which user they are "viewing as" --
        Phase 3 derives this from the bearer token instead, without touching
        the rest of this method."""
        user_row = self._user_row(as_user_id)
        if user_row is None:
            return None  # routes.py turns this into a 404

        subject_col = "subject_id_s1" if survey_id == "s1" else "subject_id_s2"
        subject_id = user_row[subject_col]

        df = read_table("survey_responses")
        df = df[(df["survey_id"] == survey_id) & (df["subject_id"] == subject_id)]
        if df.empty:
            return {"round": None, "dimensions": None, "primary_style": None, "metrics": []}

        latest_round = int(df["round"].max())
        df = df[df["round"] == latest_round]
        scale = self.schema["surveys"][survey_id]["scale"]

        if survey_id == "s2":
            # Peer-rated: this is what teammates rated about the picked user,
            # not a self-report, so it's gated on rater count, not respondent
            # count -- "who rated me what" is exactly the identity leak
            # DATA_MODEL.md §6 rule 7 protects against, even from the subject
            # themselves.
            rater_count = int(df["rater_id"].nunique())
            if rater_count < MIN_RATERS:
                return {"round": latest_round, "suppressed": True,
                        "reason": f"Fewer than {MIN_RATERS} raters for this person", "n": rater_count}
            return {"round": latest_round, "dimensions": None, "primary_style": None,
                    "metrics": self._metrics_list(df, survey_id, scale)}

        # s1: self-report, no rater-count concern -- you always may see yourself.
        disc_keys = [k for pair in DISC_ITEM_PAIRS.values() for k in pair]
        subject_scores = self._disc_subject_scores(df[df["item_key"].isin(disc_keys)], scale)
        dims = {dim: round(v, 1) for dim, v in subject_scores[subject_id].items()} \
            if subject_id in subject_scores else None
        return {"round": latest_round, "dimensions": dims,
                "primary_style": self._primary_style(dims) if dims else None,
                "metrics": self._metrics_list(df, survey_id, scale)}

    def _user_row(self, user_id):
        # Looks up one row in users.csv by user_id, or None. The only place
        # outside of real auth (Phase 3) that reads users.csv directly.
        users = read_table("users")
        match = users[users["user_id"] == user_id]
        return match.iloc[0] if not match.empty else None

    def _metrics_list(self, df, survey_id, scale):
        # Same fixed order/labels as kpis(), reused here for /me's metrics list.
        items_by_key = {i["key"]: i for i in self.schema["surveys"][survey_id]["items"]}
        metrics = []
        for key in KPI_ITEMS[survey_id]:
            item_df = df[df["item_key"] == key]
            value = round(self._normalize(item_df["value_num"], scale).mean(), 1) if not item_df.empty else None
            metrics.append({"key": key, "label": items_by_key[key]["label"], "value": value})
        return metrics

    def evolution(self, scope: Scope, survey_id: str, team_id: str | None = None, metrics_param: str | None = None):
        """Per-round mean for each requested metric across every round
        present for this scope. A round below MIN_N is nulled out per metric
        per round -- not a whole-endpoint suppression -- so one thin round
        doesn't hide the rest of a healthy trend."""
        df = read_table("survey_responses")
        df = df[df["survey_id"] == survey_id]
        if scope.can_see_all_teams:
            if team_id:
                df = df[df["team_id"] == team_id]
        else:
            df = df[df["team_id"] == scope.team_id]

        scale = self.schema["surveys"][survey_id]["scale"]
        items_by_key = {i["key"]: i for i in self.schema["surveys"][survey_id]["items"]}
        keys = metrics_param.split(",") if metrics_param else KPI_ITEMS[survey_id]
        keys = [k for k in keys if k in items_by_key]  # silently drop unknown keys

        rounds = sorted(df["round"].dropna().unique().astype(int).tolist())

        series = []
        for key in keys:
            item_df = df[df["item_key"] == key]
            values, n_per_round = [], []
            for r in rounds:
                round_df = item_df[item_df["round"] == r]
                n = int(round_df["value_num"].count())
                n_per_round.append(n)
                values.append(None if n < MIN_N else round(self._normalize(round_df["value_num"], scale).mean(), 1))
            series.append({"key": key, "label": items_by_key[key]["label"], "values": values,
                            "n_per_round": n_per_round, "direction": items_by_key[key]["direction"]})

        return {"rounds": rounds, "series": series}

    def disparity(self, scope: Scope, survey_id: str, metric: str, round_param: int | None = None):
        """Team-by-team mean of one metric, sorted descending, plus the
        spread across teams that pass MIN_N. Teams below MIN_N are dropped
        entirely and only counted -- not suppressed as a whole response.
        Every team is included regardless of scope (this widget is inherently
        cross-team); what scope controls is whether other teams' labels are
        real names or anonymized "Team A/B/..." placeholders."""
        df = read_table("survey_responses")
        df = df[(df["survey_id"] == survey_id) & (df["item_key"] == metric)]

        item = next(i for i in self.schema["surveys"][survey_id]["items"] if i["key"] == metric)
        scale = self.schema["surveys"][survey_id]["scale"]

        if round_param is not None:
            latest_round = round_param
            df = df[df["round"] == latest_round]
        elif df.empty:
            latest_round = None
        else:
            latest_round = int(df["round"].max())
            df = df[df["round"] == latest_round]

        own_team_id = scope.team_id

        teams, suppressed_teams = [], 0
        for team_id, team_df in df.groupby("team_id"):
            n = int(team_df["value_num"].count())
            if n < MIN_N:
                suppressed_teams += 1
                continue
            value = round(self._normalize(team_df["value_num"], scale).mean(), 1)
            teams.append({"team_id": team_id, "label": self._team_label(team_id),
                           "value": value, "n": n, "is_own_team": team_id == own_team_id})
        teams.sort(key=lambda t: t["value"], reverse=True)

        if not scope.can_name_other_teams:
            # Own team becomes "Your team"; every other team becomes
            # "Team A", "Team B", ... in the sorted (value) order above, so
            # the anonymous labels carry no identity of their own.
            letter = 0
            for t in teams:
                if t["is_own_team"]:
                    t["label"] = "Your team"
                else:
                    t["label"] = f"Team {chr(ord('A') + letter)}"
                    letter += 1

        if teams:
            overall_mean = round(sum(t["value"] for t in teams) / len(teams), 1)
            spread = round(max(t["value"] for t in teams) - min(t["value"] for t in teams), 1)
        else:
            overall_mean, spread = None, 0.0
        flagged = bool(spread > DISPARITY_THRESHOLD)

        return {
            "metric": {"key": item["key"], "label": item["label"], "direction": item["direction"]},
            "round": latest_round, "teams": teams, "overall_mean": overall_mean,
            "spread": spread, "flagged": flagged, "suppressed_teams": suppressed_teams,
            "caption": f"Biggest gap: {item['label']}, {spread} pts",
        }

    def _team_label(self, team_id):
        # Resolved via teams.csv, never parsed from the id -- "team-a" only
        # ever split cleanly into "Team A" by coincidence; a dynamically
        # created team's uuid4 id would render garbled the same way. Falls
        # back to the raw id on a (should-never-happen) miss.
        teams = read_table("teams")
        match = teams[teams["team_id"] == team_id] if not teams.empty else teams
        return match.iloc[0]["name"] if not match.empty else team_id
