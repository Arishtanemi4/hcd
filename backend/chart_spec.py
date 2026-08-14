"""The ChartSpec contract: the one closed JSON shape any chart in the app --
a default widget or an AI-generated one -- must fit. Lives at the project
root, like scope.py and pseudonym.py, because it is shared by more than one
service (charts/ and ai/), not owned by either one."""
from typing import Literal

from pydantic import BaseModel, model_validator


class ChartFilters(BaseModel):
    team_ids: list[str] = []
    rounds: list[int] = []


class ChartSpec(BaseModel):
    """Everything a chart request -- typed by the AI or handwritten -- is
    allowed to ask for. Anything outside this shape is rejected before any
    data is touched."""
    title: str
    type: Literal["bar", "line", "radar", "doughnut", "kpi"]
    metrics: list[str]
    group_by: Literal["team", "round", "none"]
    aggregate: Literal["mean", "count"]
    filters: ChartFilters = ChartFilters()

    @model_validator(mode="after")
    def check_arity(self):
        # Rejects chart shapes that cannot render, such as a radar with one axis.
        if self.type in ("kpi", "doughnut") and len(self.metrics) != 1:
            raise ValueError(f"{self.type} needs exactly 1 metric, got {len(self.metrics)}")
        if self.type == "radar" and len(self.metrics) < 3:
            raise ValueError("radar needs at least 3 metrics to form a shape")
        if self.type == "line" and self.group_by != "round":
            raise ValueError("line charts must group by round")
        if not self.metrics:
            raise ValueError("at least one metric is required")
        return self
