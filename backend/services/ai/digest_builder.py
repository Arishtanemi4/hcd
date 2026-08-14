"""Builds the plain-text aggregate digest the AI insights feature sends to
the model. Built entirely from MetricsService's own suppression-aware
methods, so the model can never describe a number that bypassed
k-anonymity -- no individual response is ever in this text."""
from backend.services.metrics.service import KPI_ITEMS


class DigestBuilder:
    def __init__(self, schema, metrics_service):
        self.schema = schema
        self.metrics = metrics_service

    def build(self, scope, survey_id, team_id, round_param):
        # None means there isn't enough data yet to say anything useful.
        kpis = self.metrics.kpis(scope, survey_id, team_id, round_param)
        if kpis.get("suppressed") or kpis.get("round") is None:
            return None

        survey_title = self.schema["surveys"][survey_id]["title"]
        scope_label = team_id or "All teams"
        lines = [f"Survey: {survey_title}",
                 f"Scope: {scope_label}, round {kpis['round']}, n={kpis['n']}", ""]

        value_parts = []
        for m in kpis["metrics"]:  # skip metrics with no data this round
            if m["value"] is None:
                continue
            suffix = " (lower is better)" if m["direction"] == "lower_is_better" else ""
            value_parts.append(f"{m['label'].split(':')[0]} {m['value']}{suffix}")
        lines += ["Latest round means (0-100):", "  " + ", ".join(value_parts), ""]

        movers = sorted(
            (m for m in kpis["metrics"] if m["delta_vs_previous_round"] is not None),
            key=lambda m: abs(m["delta_vs_previous_round"]), reverse=True,
        )[:2]
        if movers:
            mover_parts = [f"{m['label'].split(':')[0]} "
                            f"{'+' if m['delta_vs_previous_round'] > 0 else ''}{m['delta_vs_previous_round']}"
                            for m in movers]
            lines += ["Biggest movers since previous round:", "  " + ", ".join(mover_parts), ""]

        spread_parts = []
        for key in KPI_ITEMS[survey_id]:
            d = self.metrics.disparity(scope, survey_id, key, round_param)
            if d["teams"]:
                flag = " (flagged)" if d["flagged"] else ""
                spread_parts.append(f"{d['metric']['label'].split(':')[0]} {d['spread']}{flag}")
        if spread_parts:
            lines.append("Inter-team spreads: " + ", ".join(spread_parts))

        return "\n".join(lines).strip()
