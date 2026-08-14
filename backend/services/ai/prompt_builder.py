"""Builds the system prompt handed to the model on every /api/ai/customize
call. Built fresh each time from survey_schema.json and the live response
table, so the metric catalog and the available team ids/rounds can never
drift out of date with what the resolver actually has."""
from typing import get_args

from backend.chart_spec import ChartSpec
from backend.data_store import read_table

# Pulled straight from the pydantic model instead of hand-copied, so the
# prompt's enumerated choices can never drift from what ChartSpec actually accepts.
TYPE_VALUES = get_args(ChartSpec.model_fields["type"].annotation)
GROUP_BY_VALUES = get_args(ChartSpec.model_fields["group_by"].annotation)
AGGREGATE_VALUES = get_args(ChartSpec.model_fields["aggregate"].annotation)

_TEMPLATE = """You translate a request for a chart into a single chart specification.

Return ONLY one JSON object. No markdown, no prose, no code fences.

## The specification

{{
  "title":     string, a short chart title
  "type":      one of: {type_list}
  "metrics":   array of metric keys, chosen ONLY from the catalog below
  "group_by":  one of: {group_by_list}
  "aggregate": one of: {aggregate_list}
  "filters":   {{ "team_ids": array of strings, "rounds": array of integers }}
}}

## Rules

- "kpi" and "doughnut" require exactly one metric.
- "radar" requires at least three metrics.
- "line" must use group_by "round".
- Never group by an individual person. Only "team", "round", or "none" exist.
- Never invent a metric key. Use only the keys listed in the catalog.
- If the request cannot be expressed with these metrics, return exactly:
  {{"error": "a short explanation of what is missing"}}

## Metric catalog for survey {survey_id} ({survey_title})

{catalog}

## Available filter values

team_ids: {team_ids}
rounds:   {rounds}

## Examples

Request: "compare cognitive load across teams"
{{"title":"Cognitive load by team","type":"bar","metrics":["{example_metric}"],
 "group_by":"team","aggregate":"mean","filters":{{"team_ids":[],"rounds":[]}}}}

Request: "how has {example_concept} changed over time"
{{"title":"{example_concept} over rounds","type":"line","metrics":["{example_metric}"],
 "group_by":"round","aggregate":"mean","filters":{{"team_ids":[],"rounds":[]}}}}

Request: "show a profile across {radar_metric_count} measures"
{{"title":"Profile","type":"radar","metrics":{radar_metrics},
 "group_by":"none","aggregate":"mean","filters":{{"team_ids":[],"rounds":[]}}}}
"""


def build_system_prompt(schema, survey_id):
    """Assembles the full system prompt for one survey: the spec shape, the
    arity rules, the escape hatch, this survey's metric catalog, the real
    team ids and rounds currently in the data, and a couple of worked examples."""
    survey = schema["surveys"][survey_id]
    catalog_rows = []
    for item in survey["items"]:
        if item["type"] not in ("likert", "categorical"):
            continue
        polarity = "higher is better" if item["direction"] == "higher_is_better" else "lower is better"
        catalog_rows.append(f"{item['key']} | {item['label']} | section: {item['section']} | {polarity}")

    df = read_table("survey_responses")
    df = df[df["survey_id"] == survey_id]
    team_ids = sorted(df["team_id"].dropna().unique().tolist())
    rounds = sorted(df["round"].dropna().unique().astype(int).tolist())

    likert_items = [i for i in survey["items"] if i["type"] == "likert"]
    example_item = likert_items[0] if likert_items else survey["items"][0]
    radar_metrics = [i["key"] for i in likert_items[:4]]  # any real metrics work for the worked example

    return _TEMPLATE.format(
        type_list=" | ".join(f'"{t}"' for t in TYPE_VALUES),
        group_by_list=" | ".join(f'"{g}"' for g in GROUP_BY_VALUES),
        aggregate_list=" | ".join(f'"{a}"' for a in AGGREGATE_VALUES),
        survey_id=survey_id,
        survey_title=survey["title"],
        catalog="\n".join(catalog_rows),
        team_ids=team_ids,
        rounds=rounds,
        example_metric=example_item["key"],
        example_concept=example_item["label"].split(":")[0],
        radar_metric_count=len(radar_metrics),
        radar_metrics=radar_metrics,
    )
