# AI_SPEC.md — dashboard customization with NVIDIA NIM

How the AI prompt sidebar turns "compare cognitive load across teams" into a chart on the dashboard, and every guard that keeps it from going wrong.

Read [PLAN.md](./PLAN.md) for context and [API_SPEC.md](./API_SPEC.md) for the endpoint shapes.

---

## 1. Why not generated React code

The original brief asked for the AI to generate ReactJS code using Chart.js, store it (CSV in v0), and render that script in place of the dashboard.

**We are not doing that, and the reason should be stated plainly rather than discovered later.**

Rendering model-authored JSX means transpiling a string at runtime and executing it in the user's browser. That is arbitrary code execution: the generated code can read `localStorage` (where the auth token lives), call any endpoint as the logged-in user, or exfiltrate whatever is on the page. There is no reliable way to sanitize JavaScript — every allowlist of "safe" syntax has been escaped by someone. And the attack does not require a malicious model, only a user who pastes someone else's prompt.

**What we do instead:** the model returns a small, closed JSON object describing the chart. A fixed React component reads that object and renders it.

What the user experiences is identical — describe a chart in words, get that chart. What changes is the artifact stored in `charts.csv`: validated JSON rather than JSX.

**The honest trade-off:** the AI cannot invent chart types beyond the five supported, cannot write custom layout, and cannot compute a metric that the backend does not already compute. If the project later needs genuinely novel visuals, the answer is to widen `ChartSpec`, not to reopen code generation.

There is a second benefit worth keeping in mind. Because the model emits a spec and never data:

- **A hallucinated number cannot reach the user.** The model has no channel through which to emit a number — every value on every chart comes from pandas reading the CSV.
- **Prompt injection has a bounded blast radius.** The worst a hostile prompt can produce is a spec, and a spec is validated against closed enums before anything happens.

Do not "improve" this back into code generation.

---

## 2. The NIM client

NVIDIA NIM exposes an OpenAI-compatible API, so the `openai` SDK works directly against it.

```python
class NimClient:
    """Wraps the NVIDIA NIM chat endpoint so the rest of the app never touches the
    HTTP details. The API key is read at call time rather than at import, which is
    what lets the app start and the dashboard work when no key is configured."""

    def __init__(self):
        self.base_url = os.getenv("NVIDIA_BASE_URL", "https://integrate.api.nvidia.com/v1")
        self.model = os.getenv("NVIDIA_MODEL")

    def is_configured(self):
        return bool(os.getenv("NVIDIA_API_KEY"))

    def chat(self, system, user, timeout=20):
        client = OpenAI(base_url=self.base_url, api_key=os.getenv("NVIDIA_API_KEY"))
        resp = client.chat.completions.create(
            model=self.model,
            messages=[{"role": "system", "content": system},
                      {"role": "user", "content": user}],
            temperature=0.1,
            response_format={"type": "json_object"},
            timeout=timeout,
        )
        return resp.choices[0].message.content
```

### Settings and why

| Setting | Value | Reason |
|---|---|---|
| `temperature` | `0.1` | The same request should produce the same chart. Creativity is not wanted here. |
| `response_format` | `{"type": "json_object"}` | Removes the most common failure — markdown fences around the JSON — at the source. |
| `timeout` | 20 s, hard | A hung request must not hold a dashboard tile open indefinitely. |

### `.env`

```
NVIDIA_BASE_URL=https://integrate.api.nvidia.com/v1
NVIDIA_API_KEY=nvapi-...
NVIDIA_MODEL=meta/llama-3.1-70b-instruct
HCD_SECRET=change-me
```

`.env.example` is committed with placeholder values. `.env` is gitignored. The project owner supplies the real base URL, key, and model id.

**The key is checked lazily, at call time, never at import.** A missing key must not break app startup — it must only make the AI endpoints return "AI is not configured" while the entire rest of the dashboard works normally. Importing the AI router must never raise.

---

## 3. `ChartSpec` — the contract

The pydantic model and the JSON schema in the system prompt describe the same thing. When one changes, the other must change with it — build the prompt's schema section **from** the model where practical.

```python
class ChartFilters(BaseModel):
    team_ids: list[str] = []
    rounds: list[int] = []


class ChartSpec(BaseModel):
    """The complete description of a chart the app can draw. Everything the AI is
    allowed to ask for is one of these, and everything outside this shape is
    rejected before any data is touched."""
    title: str
    type: Literal["bar", "line", "radar", "doughnut", "kpi"]
    metrics: list[str]                          # survey-scoped keys, e.g. "s1.cognitive_load"
    group_by: Literal["team", "round", "none"]  # note: no "person"
    aggregate: Literal["mean", "count"]
    filters: ChartFilters = ChartFilters()
```

### What was deliberately left out, and why

| Cut | Reason |
|---|---|
| A free-form `options` dict | An unvalidatable hole and an unlimited surface for the model to fill. Styling belongs in `SpecChart`, where it is written once and applied consistently. |
| `scatter` | Needs two metrics on two axes and a different resolve path. Adds a whole second code path for a chart nobody asked for. |
| `median`, `std` | `mean` and `count` cover every default widget. Add more when a real request needs them. |
| `person` in `group_by` | Anonymity. Because it is a pydantic `Literal`, the model **structurally cannot** request a per-person breakdown — that is a type-level guarantee, not a prompt instruction a model might ignore. |
| General filter expressions | `ChartFilters` is a fixed struct with two lists. A general expression language would be a second, unvalidated query surface. |

### Arity validation

The prompt will describe the rules and the model will sometimes ignore them, so enforce them in code:

```python
@model_validator(mode="after")
def check_arity(self):
    """Rejects chart shapes that cannot render, such as a radar with one axis. The
    prompt asks for these rules too, but a model will occasionally break them, and a
    broken chart is worse than a clear error."""
    if self.type in ("kpi", "doughnut") and len(self.metrics) != 1:
        raise ValueError(f"{self.type} needs exactly 1 metric, got {len(self.metrics)}")
    if self.type == "radar" and len(self.metrics) < 3:
        raise ValueError("radar needs at least 3 metrics to form a shape")
    if self.type == "line" and self.group_by != "round":
        raise ValueError("line charts must group by round")
    if not self.metrics:
        raise ValueError("at least one metric is required")
    return self
```

### Metric keys need a second check

Pydantic validates that `metrics` is a list of strings. It cannot know that `s1.team_morale` does not exist. After model validation, check every key against the selected survey's schema:

```python
unknown = [m for m in spec.metrics if m not in schema_keys]
```

This is the most common real failure, and it is invisible to pydantic.

---

## 4. The system prompt

Build it fresh on every request. **Never hardcode the metric catalog** — generate it from `survey_schema.json` at call time, or the prompt and the schema will drift apart and the model will start requesting metrics that were renamed months ago.

```
You translate a request for a chart into a single chart specification.

Return ONLY one JSON object. No markdown, no prose, no code fences.

## The specification

{
  "title":     string, a short chart title
  "type":      one of: "bar" | "line" | "radar" | "doughnut" | "kpi"
  "metrics":   array of metric keys, chosen ONLY from the catalog below
  "group_by":  one of: "team" | "round" | "none"
  "aggregate": one of: "mean" | "count"
  "filters":   { "team_ids": array of strings, "rounds": array of integers }
}

## Rules

- "kpi" and "doughnut" require exactly one metric.
- "radar" requires at least three metrics.
- "line" must use group_by "round".
- Never group by an individual person. Only "team", "round", or "none" exist.
- Never invent a metric key. Use only the keys listed in the catalog.
- If the request cannot be expressed with these metrics, return exactly:
  {"error": "a short explanation of what is missing"}

## Metric catalog for survey {survey_id} ({survey_title})

{key} | {label} | section: {section} | {higher|lower} is better
...

## Available filter values

team_ids: {actual team ids present in the data}
rounds:   {actual round numbers present in the data}

## Examples

Request: "compare cognitive load across teams"
{"title":"Cognitive load by team","type":"bar","metrics":["s1.cognitive_load"],
 "group_by":"team","aggregate":"mean","filters":{"team_ids":[],"rounds":[]}}

Request: "how has productivity changed over time"
{"title":"Productivity over rounds","type":"line","metrics":["s1.overall_productivity"],
 "group_by":"round","aggregate":"mean","filters":{"team_ids":[],"rounds":[]}}

Request: "show the working style profile"
{"title":"Working style profile","type":"radar",
 "metrics":["s1.style_take_charge","s1.style_persuade_rally",
            "s1.style_prioritize_harmony","s1.style_focus_accuracy"],
 "group_by":"none","aggregate":"mean","filters":{"team_ids":[],"rounds":[]}}
```

### The seven things the prompt must contain

1. "Return ONLY one JSON object. No markdown, no prose, no code fences."
2. The full spec shape with **every allowed value enumerated as a literal**. Do not write "a chart type" and hope.
3. **The metric catalog for the selected survey only**, built at request time from the schema. Including the other survey's keys invites cross-survey specs that violate locked decision 6.
4. The **actual** team ids and round numbers currently in the data, so filters are valid rather than plausible.
5. The arity rules in prose, plus "never group by an individual person" — belt and braces alongside the validator.
6. Two or three worked examples. One bar-by-team, one line-over-rounds, one radar.
7. **The escape hatch:** `{"error": "..."}` as a legal response.

Item 7 is the one most often left out and it matters more than the retry does. A model with no legal way to fail will invent a metric key rather than admit it cannot answer — every refusal channel you close turns into a hallucination. Giving it a way to say "I can't" removes the pressure to fabricate.

---

## 5. Failure modes and guards

Ranked roughly by how often they will happen.

| # | Failure | Guard |
|---|---|---|
| 1 | Markdown fences or prose wrapped around the JSON | `response_format={"type": "json_object"}`. Fall back to extracting the first balanced `{...}` from the string. |
| 2 | **Hallucinated metric keys** — the dominant failure | Validate against the schema's key list. On retry, feed back `difflib.get_close_matches(bad_key, valid_keys, n=3)` — a suggestion corrects the model far more reliably than a raw `ValidationError`. |
| 3 | Filter values that do not exist (a team id it made up) | Validate against real ids and **drop** the unknown ones rather than failing the whole spec. A chart of all teams beats no chart. |
| 4 | Arity mismatch — a radar with one metric | The `model_validator` in § 3. |
| 5 | Cardinality explosion — more series than a chart can show | Cap at `config.MAX_SERIES` (12). Truncate, set `meta.truncated: true`, and tell the user in the sidebar. |
| 6 | Filters that match no rows | The resolver returns `{"labels": [], "datasets": [], "meta": {"empty_reason": "..."}}` and `SpecChart` renders an empty state. **Chart.js given empty data paints a blank canvas that looks exactly like a crash** — the reason string is what distinguishes them. |
| 7 | NIM returns 401 / 429 / 5xx, or times out | 20 s hard timeout, lazy key check, a friendly message. The dashboard must fully load with the AI down. |
| 8 | The same prompt gives a different chart each time | `temperature=0.1`, plus a cache keyed on `hash(prompt + schema_version + scope)` so re-asking is free and stable. |
| 9 | A prompt long enough to blow the context or the bill | Cap the user prompt at 500 characters, enforced on both the client and the server. |

### Retry policy

1. Call the model. Parse and validate.
2. On failure, **retry exactly once**, appending the validation error and any close-match suggestions to the conversation.
3. On a second failure, return `{"ok": false, "error": "Could not build a chart from that request", "detail": "..."}`.

One retry, not a loop. A model that fails twice on the same input with the error in front of it is not going to succeed on the fifth attempt; it will just spend twenty seconds of the user's time.

The sidebar shows the message and **keeps the prompt text** so the user can edit rather than retype.

### Debug log

Every raw model response is appended to `backend/data/ai_debug.log` with its prompt, the parsed result, and any validation error. `super_user` reads it through `GET /api/ai/debug`. When a prompt "doesn't work", this is the only thing that explains why.

---

## 6. The full pipeline

```
User types in the right sidebar
  ▼
POST /api/ai/customize {prompt, survey_id, page}
  ▼
prompt > 500 chars?  ──► reject
  ▼
NIM configured?      ──► no: {"error": "AI is not configured"}
  ▼
build system prompt  ◄── survey_schema.json + real team ids + real rounds
  ▼
NimClient.chat(...)                                    [20s timeout]
  ▼
strip fences, json.loads
  ├─► model returned {"error": ...}?  ──► show it to the user, stop
  ▼
ChartSpec.model_validate   +   metric keys exist in this survey?
  ├─► fail ──► retry once with the error and close matches
  │             └─► fail again ──► {"ok": false, "error": ...}
  ▼
apply the caller's scope mask     ← spec.filters is NOT a security boundary
  ▼
resolve spec -> {labels, datasets} via the charts service
  ▼
apply the k-anonymity guard
  ▼
save to charts.csv (spec_json + source_prompt)
  ▼
return {ok: true, chart_spec, chart_id, resolved}
  ▼
SpecChart renders it in the sidebar preview; user clicks Add to dashboard
```

### The security note in the middle of that diagram

**Scoping is applied server-side, after validation, and `spec.filters` is never trusted.**

A spec asking for a team the caller may not see is **silently narrowed**, not rejected. Narrowing rather than rejecting matters: an AI-generated spec that overreaches still produces a useful chart of what the user *is* allowed to see, instead of an error the user cannot act on because they cannot see the spec.

---

## 7. AI insights — a different feature

The insights widget and the prompt sidebar are frequently conflated. They are not the same thing and they have opposite data-flow properties:

| | Right sidebar (customize) | AI insights widget |
|---|---|---|
| Output | A chart spec | 3–5 sentences of text |
| Does the model see data? | **No, never** | Yes — but only an aggregated digest |
| Trigger | The user types a prompt | Page load, served from cache |
| Failure | Message in the sidebar | "AI is not configured" in the card |

### The digest

The backend builds a compact text summary and sends *that*:

```
Survey: MSc Data Science — Team Psychology & Cognitive Load
Scope: Team A, rounds 1-3, n=6 per round

Latest round means (0-100):
  Domain Knowledge 72, Teamwork 65, Cognitive Load 78 (lower is better),
  Problem-Solving Confidence 60, Overall Productivity 55

Biggest movers since round 2:
  Cognitive Load +12, Overall Productivity -8

Inter-team spreads: Cognitive Load 21 (flagged), Teamwork 6
```

This is the one place in the system where the model sees numbers — and they are already aggregated and already k-suppressed, so it is safe by construction. No individual response ever appears in it.

The request asks for 3–5 short observational bullets, and instructs the model to describe what the numbers show without diagnosing individuals or recommending personnel action.

### Caching

Results are cached in `ai_insights_cache.json`, keyed by `f"{survey_id}:{team_id}:{round}"`. A page load must never block on a model call — it reads the cache, and the user presses Refresh to regenerate.

---

## 8. Build order

From [EXECUTE.md](./EXECUTE.md), Phase 5, and worth restating because the order is not obvious:

1. `ChartSpec`, `POST /api/charts/resolve`, and `SpecChart` — **proven end to end with handwritten specs and no LLM at all.**
2. Then wire NIM, with validation and the single retry.
3. Then persist to `charts.csv`.
4. Then the insights card.

Introducing the model before the render path works means debugging two unknowns at once: when nothing appears on screen you cannot tell whether the model produced a bad spec or the renderer cannot draw a good one. Get step 1 working with a spec you typed yourself, and every later failure has exactly one possible cause.
