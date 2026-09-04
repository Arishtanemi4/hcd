"""Resolves a ChartSpec against the long response table. This is the one
place any chart in the app gets its numbers -- the checked-in default
widgets and every AI-generated chart alike."""
from backend.config import DISPARITY_THRESHOLD, MAX_SERIES, MIN_N
from backend.data_store import append_rows, read_table, write_table
from backend.chart_spec import ChartSpec
from backend.scope import Scope

import json
import uuid
from datetime import datetime, timezone

import pandas as pd


class ChartsService:
    def __init__(self, schema):
        self.schema = schema  # the parsed survey_schema.json dict, loaded once by routes.py

    def _normalize(self, raw, scale):
        # Rescales a raw answer onto 0-100 so a 1-5 item and a 1-10 item can share an axis.
        return (raw - scale["min"]) / (scale["max"] - scale["min"]) * 100

    def _survey_id_for(self, metrics):
        # Every metric key is "s1.something" or "s2.something" -- a spec may
        # only mix metrics from one survey, never both.
        prefixes = {m.split(".")[0] for m in metrics}
        if len(prefixes) != 1:
            raise ValueError("metrics must all belong to exactly one survey")
        survey_id = next(iter(prefixes))
        if survey_id not in self.schema["surveys"]:
            raise ValueError(f"unknown survey '{survey_id}'")
        return survey_id

    def resolve(self, scope: Scope, spec: ChartSpec):
        """Turns a validated ChartSpec into {labels, datasets, meta} that
        SpecChart can hand straight to Chart.js. The scope mask is applied
        after validation -- spec.filters is a preference, never a security
        boundary, so a requested team the caller can't see is narrowed away
        silently rather than rejected."""
        survey_id = self._survey_id_for(spec.metrics)
        items_by_key = {i["key"]: i for i in self.schema["surveys"][survey_id]["items"]}
        unknown = [m for m in spec.metrics if m not in items_by_key]
        if unknown:
            raise ValueError(f"unknown metric key(s): {unknown}")
        scale = self.schema["surveys"][survey_id]["scale"]
        direction = items_by_key[spec.metrics[0]]["direction"] if len(spec.metrics) == 1 else None

        df = read_table("survey_responses")
        df = df[(df["survey_id"] == survey_id) & (df["item_key"].isin(spec.metrics))]

        # A team-grouped chart is inherently cross-team -- every team stays
        # visible regardless of role, same as disparity(); the scope only
        # controls whether other teams' labels get anonymized later. Every
        # other grouping (a single aggregate, or a trend line) narrows to the
        # caller's own team unless they can see every team.
        if spec.group_by == "team":
            allowed_teams = None
            if spec.filters.team_ids:
                df = df[df["team_id"].isin(spec.filters.team_ids)]
        else:
            allowed_teams = None if scope.can_see_all_teams else {scope.team_id}
            if spec.filters.team_ids:
                requested = set(spec.filters.team_ids)
                allowed_teams = requested if allowed_teams is None else allowed_teams & requested
            if allowed_teams is not None:
                df = df[df["team_id"].isin(allowed_teams)]

        if spec.filters.rounds:
            df = df[df["round"].isin(spec.filters.rounds)]
        elif spec.group_by != "round" and not df.empty:
            # Default to the latest round present in this scope, same as kpis()/disc().
            df = df[df["round"] == int(df["round"].max())]

        # Checked BEFORE the k-anonymity count. An empty scope has n=0, which
        # would otherwise print a misleading "fewer than 4 responses" for a
        # filter combination that simply matches nothing.
        if df.empty:
            return {"labels": [], "datasets": [], "meta": {
                "n": 0, "suppressed": False, "empty_reason": "No responses match these filters",
                "y_axis": "0-100", "direction": direction}}

        if spec.group_by == "none":
            result = self._resolve_none(df, spec, items_by_key, scale, direction)
        elif spec.group_by == "team":
            result = self._resolve_team(df, spec, items_by_key, scale, scope, direction)
        else:
            result = self._resolve_round(df, spec, items_by_key, scale, direction)

        latest_round = result.pop("_latest_round", None)
        if spec.type == "kpi" and spec.group_by == "none" and not result["meta"].get("suppressed"):
            current_value = result["datasets"][0]["data"][0] if result["datasets"] else None
            result["meta"]["delta_vs_previous_round"] = self._kpi_delta(
                survey_id, spec.metrics[0], allowed_teams, latest_round, scale, current_value)
        return result

    def _aggregate(self, item_df, aggregate, scale):
        # count is a plain row count; mean normalizes to 0-100 first, same
        # formula MetricsService uses everywhere else.
        if item_df.empty:
            return None
        if aggregate == "count":
            return int(item_df["value_num"].count())
        return round(self._normalize(item_df["value_num"], scale).mean(), 1)

    def _resolve_none(self, df, spec, items_by_key, scale, direction):
        # One group covering the whole scope -- one value per metric. This is
        # what powers a kpi card, a doughnut, and the radar's axes.
        n = int(df["subject_id"].nunique())
        if n < MIN_N:
            return {"labels": [], "datasets": [], "meta": {
                "suppressed": True, "reason": f"Fewer than {MIN_N} responses in this group",
                "n": n, "empty_reason": None, "y_axis": "0-100", "direction": direction}}
        labels = [items_by_key[m]["label"] for m in spec.metrics]
        values = [self._aggregate(df[df["item_key"] == m], spec.aggregate, scale) for m in spec.metrics]
        return {"labels": labels, "datasets": [{"label": spec.title, "data": values}],
                "meta": {"n": n, "suppressed": False, "empty_reason": None, "y_axis": "0-100",
                          "direction": direction},
                "_latest_round": int(df["round"].max())}

    def _resolve_team(self, df, spec, items_by_key, scale, scope, direction):
        # One dataset per metric across the teams that pass MIN_N, sorted by
        # the first metric's value descending -- the same shape and ordering
        # disparity() already uses, generalized to N metrics instead of 1.
        primary_metric = spec.metrics[0]
        team_ids = sorted(df["team_id"].dropna().unique().tolist())
        kept, suppressed_teams = [], 0
        for team_id in team_ids:
            team_df = df[(df["team_id"] == team_id) & (df["item_key"] == primary_metric)]
            if int(team_df["value_num"].count()) < MIN_N:
                suppressed_teams += 1
                continue
            kept.append(team_id)

        def sort_key(team_id):
            team_df = df[(df["team_id"] == team_id) & (df["item_key"] == primary_metric)]
            return self._aggregate(team_df, spec.aggregate, scale) or 0
        kept.sort(key=sort_key, reverse=True)

        truncated = len(kept) > MAX_SERIES
        kept = kept[:MAX_SERIES]
        labels = self._anonymize_team_labels(kept, scope)

        datasets = []
        for m in spec.metrics:
            data = [self._aggregate(df[(df["team_id"] == tid) & (df["item_key"] == m)], spec.aggregate, scale)
                    for tid in kept]
            datasets.append({"label": items_by_key[m]["label"], "data": data})

        n = int(df[df["team_id"].isin(kept)]["subject_id"].nunique())
        meta = {"n": n, "suppressed": len(kept) == 0, "empty_reason": None, "y_axis": "0-100",
                "direction": direction, "truncated": truncated, "suppressed_teams": suppressed_teams}
        if meta["suppressed"]:
            meta["reason"] = f"Fewer than {MIN_N} responses in this group"
        # spread/flagged/caption/overall_mean only make sense for one metric
        # on the 0-100 mean scale -- the same statistics disparity() already
        # computes. overall_mean also drives the frontend's dashed reference
        # line, generically, for any team-grouped single-metric chart.
        if len(spec.metrics) == 1 and spec.aggregate == "mean" and kept:
            values = datasets[0]["data"]
            spread = round(max(values) - min(values), 1)
            overall_mean = round(sum(values) / len(values), 1)
            meta.update(spread=spread, flagged=bool(spread > DISPARITY_THRESHOLD), overall_mean=overall_mean,
                        caption=f"Biggest gap: {items_by_key[primary_metric]['label']}, {spread} pts")

        return {"labels": labels, "datasets": datasets, "meta": meta,
                "_latest_round": int(df["round"].max()) if not df.empty else None}

    def _anonymize_team_labels(self, team_ids, scope):
        # Same rule MetricsService.disparity() already uses: own team becomes
        # "Your team", every other team becomes "Team A"/"Team B"... in the
        # given (already value-sorted) order, so the labels carry no identity.
        if scope.can_name_other_teams:
            # Resolved via teams.csv, never parsed from the id -- see
            # MetricsService._team_label()'s identical fix and reasoning.
            teams = read_table("teams")
            names = {}
            if not teams.empty:
                names = dict(zip(teams["team_id"], teams["name"]))
            return [names.get(t, t) for t in team_ids]
        labels, letter = [], 0
        for t in team_ids:
            if t == scope.team_id:
                labels.append("Your team")
            else:
                labels.append(f"Team {chr(ord('A') + letter)}")
                letter += 1
        return labels

    def _resolve_round(self, df, spec, items_by_key, scale, direction):
        # One dataset per metric across every round present, each round's
        # value nulled (not dropped) below MIN_N so the line still spans the
        # right x-axis -- mirrors evolution() exactly.
        rounds = sorted(df["round"].dropna().unique().astype(int).tolist())
        datasets = []
        for m in spec.metrics:
            item_df = df[df["item_key"] == m]
            values, n_per_point = [], []
            for r in rounds:  # one point per round, in order
                round_df = item_df[item_df["round"] == r]
                n = int(round_df["value_num"].count())
                n_per_point.append(n)
                values.append(None if n < MIN_N else self._aggregate(round_df, spec.aggregate, scale))
            # n_per_point rides along on the dataset (not meta) since each
            # point can have a different n -- a reader needs to see when two
            # points on the same line aren't comparable.
            datasets.append({"label": items_by_key[m]["label"], "data": values, "n_per_point": n_per_point})
        n = int(df["subject_id"].nunique())
        return {"labels": rounds, "datasets": datasets,
                "meta": {"n": n, "suppressed": False, "empty_reason": None, "y_axis": "0-100",
                          "direction": direction},
                "_latest_round": rounds[-1] if rounds else None}

    def _kpi_delta(self, survey_id, key, allowed_teams, latest_round, scale, current_value):
        # Same shape as MetricsService._delta(): compares against the
        # previous round actually present in the data, not latest_round - 1.
        if current_value is None or latest_round is None:
            return None
        df = read_table("survey_responses")
        df = df[(df["survey_id"] == survey_id) & (df["item_key"] == key) & (df["round"] < latest_round)]
        if allowed_teams is not None:
            df = df[df["team_id"].isin(allowed_teams)]
        if df.empty:
            return None
        prev_round = int(df["round"].max())
        prev_mean = self._normalize(df[df["round"] == prev_round]["value_num"], scale).mean()
        return round(current_value - prev_mean, 1)

    def list_charts(self, scope: Scope, survey_id: str, page: str | None = None):
        # Own charts only, unless the caller is a super_user who may see every chart.
        df = read_table("charts")
        if df.empty:
            return []
        df = df[df["survey_id"] == survey_id]
        if scope.role != "super_user":
            df = df[df["owner_user_id"] == scope.user_id]
        if page:
            df = df[df["page"] == page]
        return [self._row_to_chart(row) for _, row in df.sort_values("position").iterrows()]

    def _row_to_chart(self, row):
        return {"chart_id": row["chart_id"], "title": row["title"], "page": row["page"],
                "position": int(row["position"]), "spec": json.loads(row["spec_json"]),
                "source_prompt": row["source_prompt"], "created_at": row["created_at"]}

    def save_chart(self, scope: Scope, survey_id: str, page: str, title: str,
                    spec: ChartSpec, source_prompt: str | None = None):
        # position is one past the highest this owner already has on this
        # page, so newly added charts always land at the end.
        df = read_table("charts")
        page_rows = df[(df["page"] == page) & (df["owner_user_id"] == scope.user_id)] if not df.empty else df
        next_position = int(page_rows["position"].max()) + 1 if not page_rows.empty else 0
        row = {
            "chart_id": str(uuid.uuid4()), "owner_user_id": scope.user_id, "survey_id": survey_id,
            "page": page, "position": next_position, "title": title,
            "spec_json": spec.model_dump_json(),  # pandas' default CSV quoting round-trips this cleanly
            "source_prompt": source_prompt or "", "created_at": datetime.now(timezone.utc).isoformat(),
        }
        append_rows("charts", [row])
        return self._row_to_chart(pd.Series(row))

    def reorder_charts(self, scope: Scope, survey_id: str, page: str, chart_ids: list[str]):
        """Rewrites `position` for every chart on one page in one bulk write,
        after a drag-and-drop. The given id list must be exactly the set of
        ids the caller already owns on this survey+page -- a stale client or
        someone else's chart id is rejected rather than silently partially
        applied."""
        df = read_table("charts")
        if df.empty:
            existing_ids = set()
        else:
            mask = (df["survey_id"] == survey_id) & (df["page"] == page)
            if scope.role != "super_user":
                mask &= df["owner_user_id"] == scope.user_id
            existing_ids = set(df.loc[mask, "chart_id"])
        if set(chart_ids) != existing_ids:
            return "mismatch"
        for position, chart_id in enumerate(chart_ids):
            df.loc[df["chart_id"] == chart_id, "position"] = position
        write_table("charts", df)
        return "ok"

    def delete_chart(self, scope: Scope, chart_id: str):
        # Returns a short status string; routes.py turns it into the right HTTP code.
        df = read_table("charts")
        match = df[df["chart_id"] == chart_id]
        if match.empty:
            return "not_found"
        if scope.role != "super_user" and match.iloc[0]["owner_user_id"] != scope.user_id:
            return "forbidden"
        write_table("charts", df[df["chart_id"] != chart_id])
        return "ok"
