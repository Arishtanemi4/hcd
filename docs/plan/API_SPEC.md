# API_SPEC.md — backend endpoints

Every endpoint the FastAPI backend exposes, with its request shape, response shape, and who may call it.

Read [PLAN.md](./PLAN.md) for architecture and [DATA_MODEL.md](./DATA_MODEL.md) for what the data means.

---

## 0. Conventions

- All paths are prefixed `/api`.
- Every endpoint except `POST /api/auth/login` requires `Authorization: Bearer <token>`.
- Responses are JSON. Errors use `{"error": "...", "detail": "..."}` with an appropriate HTTP status.
- Routers live in `backend/services/<service>/routes.py` and are mounted in `backend/main.py`.

### The two enforcement layers

Both are required on every data endpoint, and they answer different questions:

| Layer | Where | Question it answers |
|---|---|---|
| `require_role(...)` | A FastAPI dependency on the route | "May you call this endpoint at all?" |
| The **scope mask** | Inside the service, from the caller's role and `team_id` | "Which rows may you see?" |

A route guard alone lets a `team_member` call `/api/metrics/disparity` and read every team's numbers. The scope mask is what stops that.

### The `scope` object

Every metrics function takes an explicit `scope` argument. Build it once, in the dependency, and pass it down:

```python
@dataclass
class Scope:
    """Carries who is asking and what they are allowed to see, so every metrics
    function can filter rows the same way. Building this in one place is what stops
    each endpoint from re-implementing the role rules slightly differently."""
    user_id: str
    role: str
    team_id: str
    can_see_all_teams: bool     # True for stakeholder and super_user
    can_name_other_teams: bool  # True for stakeholder and super_user
```

Write metrics functions to take `scope` from the very first phase, even while it is always the permissive one — that is what stops the auth phase from becoming a rewrite.

### CORS

Allow the Vite dev origin (`http://localhost:5173`) in development. Configure it in `main.py`.

---

## 1. Auth — `/api/auth`

### `POST /api/auth/login`

Public.

**Request**
```json
{ "email": "aisha@example.com", "password": "..." }
```

**Response 200**
```json
{
  "token": "eyJ1c2VyX2lkIjoi...",
  "user": { "user_id": "u-1", "name": "Aisha", "role": "team_member", "team_id": "team-a" }
}
```

**Response 401** — `{"error": "Invalid email or password"}`. Return the same message for an unknown email and a wrong password; distinguishing them tells an attacker which emails are registered.

Tokens are signed with `itsdangerous.URLSafeTimedSerializer(HCD_SECRET)`, which gives signing plus expiry in three lines. Verify with `max_age` on every request. Do not hand-roll an HMAC loop for this.

### `GET /api/auth/me`

Any authenticated role. Returns the same `user` object as login. The frontend calls it on boot to restore a session from a stored token.

### `POST /api/auth/signup`

Public. Creates a new `team_member` account — signup can never produce a `stakeholder` or `super_user`.

**Request**
```json
{ "name": "Priya", "email": "priya@example.com", "password": "..." }
```

**Response 201**
```json
{
  "token": "eyJ1c2VyX2lkIjoi...",
  "user": { "user_id": "u-21", "name": "Priya", "role": "team_member", "team_id": "" }
}
```

Same token shape as login, so the frontend can log the new user straight in — no separate login step.

**Phase 8: `team_id` is optional.** Earlier phases required it, validated against a hardcoded 4-team list. As of Phase 8, teams are a real, user-creatable entity (`teams.csv` — see § "Teams" below and [DATA_MODEL.md](./DATA_MODEL.md)); the signup request may omit `team_id` entirely, and the new account is created with `team_id: ""` (a `team_member` with no team yet). If `team_id` is given, it must exist in `teams.csv` — **Response 422** `{"error": "Unknown team"}` otherwise. A team-less `team_member` joins or creates a team afterward via `PATCH /api/auth/me/team` / `POST /api/teams` (see below), reachable from the frontend's `/profile` page. They are blocked (403) from uploading a CSV or submitting the survey form until they do — see `require_team()` under § 2.

**Response 409** — `{"error": "An account with that email already exists"}`. Email uniqueness is checked case-insensitively against `users.csv`.

Uses the same `make_salt()`/`hash_password()` helpers as login — a signup row goes through the identical pbkdf2 scheme, never a bare-hash shortcut.

### `PATCH /api/auth/me/team` (Phase 8)

**`team_member` only** — 403 for `stakeholder`/`super_user`, the same restriction decision 9 already places on who signup can assign a team to.

**Request** — `{ "team_id": "..." }`, must exist in `teams.csv` (**Response 404** — `{"error": "Team not found"}` otherwise).

**Response 200** — the caller's updated `user` object, same shape as login/`/me`, so `AuthContext` can update in place with no re-login required.

Updates only the caller's own `users.csv` row. Usable both for a team-less `team_member`'s first join and for switching teams later — the endpoint just overwrites the cell either way, so no separate "switch team" endpoint is needed.

---

## 2. Surveys — `/api/surveys`

### `GET /api/surveys`

Any role. Populates the survey picker.

```json
[
  { "survey_id": "s1", "title": "MSc Data Science — Team Psychology & Cognitive Load",
    "rating_model": "self", "item_count": 13, "response_count": 702, "rounds": [1, 2, 3] },
  { "survey_id": "s2", "title": "ProjectHack 27 — Team Cognitive Load & AI Readiness",
    "rating_model": "peer", "item_count": 17, "response_count": 0, "rounds": [] }
]
```

`response_count` counts responses **visible to the caller** under their scope.

### `GET /api/surveys/{survey_id}/schema`

Any role. Drives the survey form and, at the LLM layer, the metric catalog.

```json
{
  "survey_id": "s1",
  "title": "...",
  "rating_model": "self",
  "scale": { "kind": "likert5", "min": 1, "max": 5,
             "labels": ["Very low", "Low", "Moderate", "High", "Very high"], "assumed": true },
  "sections": [
    { "name": "Team Health",
      "items": [ { "key": "s1.domain_knowledge", "label": "...", "type": "likert",
                   "direction": "higher_is_better", "options": null } ] }
  ]
}
```

Items of type `meta` and `ignore` are **not** returned — they are not questions.

### `POST /api/surveys/{survey_id}/responses`

Any role. Submits one completed survey.

**Request**
```json
{
  "subject_ref": null,
  "answers": { "s1.domain_knowledge": 4, "s1.cognitive_load": 2 }
}
```

`subject_ref` is `null` for self-report surveys. For a peer-rated survey (`s2`) it identifies who is being rated; the server pseudonymizes it.

**Phase 8: gated behind `require_team()`.** A `team_member` with no `team_id` gets **403** here — see the upload endpoint below for why this has to be a hard server-side precondition, not just a hidden form.

The server derives everything else and never trusts the client for it:

| Field | Source |
|---|---|
| `subject_id` | Pseudonymized `subject_ref`, or the caller for self-report |
| `rater_id` | Pseudonymized caller |
| `rating_type` | `self` if they match, else `peer` |
| `team_id` | The caller's row in `users.csv` |
| `round` | `config.CURRENT_ROUND` |
| `submitted_at` | Now |

**Response 201** — `{"rows_added": 13, "round": 1}`
**Response 422** — a value outside the survey's scale, or an unknown item key.

### `POST /api/surveys/{survey_id}/upload`

**`team_member` or `super_user`** (not `stakeholder`, who stays view-only). Multipart form.

| Field | Required | Notes |
|---|---|---|
| `file` | yes | The CSV |
| `round` | **yes** | Integer round label. No default — neither survey carries a time column, so this cannot be inferred. |
| `subject_column` | no | Which column identifies the person, if any. Relevant to open assumption 4 in [DATA_MODEL.md](./DATA_MODEL.md). |

Runs the pipeline in [DATA_MODEL.md](./DATA_MODEL.md) § 5: save verbatim → map columns → pseudonymize → validate → melt to long → append.

**Team scoping for `team_member` callers (Phase 7):** the CSV's own team meta column (`group number` for `s1`, `Team` for `s2`) is trusted only when the caller is `super_user`. For a `team_member` caller, every uploaded row's `team_id` is forced to the caller's own `scope.team_id`, and the CSV's team column is ignored — a non-admin can only ever contribute their own team's data, regardless of what the file claims.

**Team required (Phase 8):** gated behind a new `require_team()` dependency — a `team_member` whose `team_id` is `""` gets **403** before the pipeline runs at all, rather than having every row silently forced to `team_id=""` (a value no scope filter could ever surface again, since every filter in this app is an equality match). The caller must join or create a team first (`GET`/`POST /api/teams`, `PATCH /api/auth/me/team`). `stakeholder`/`super_user` are unaffected — the gate only applies to `team_member`, matching this route's existing role gate.

**Response 200**
```json
{
  "rows_added": 384,
  "rows_rejected": 6,
  "raw_file": "data/raw/20260813T1912_projecthack.csv",
  "ignored_columns": ["Unnamed: 16"],
  "unmapped_columns": ["Timestamp"],
  "errors": [ { "row": 12, "column": "Wellbeing", "reason": "Value 11 is outside scale 1-10" } ]
}
```

Errors must name the row and the column. An import that fails with "invalid value" and no location cannot be debugged against a 400-row spreadsheet.

---

## 3. Teams — `/api/teams` (Phase 8)

Teams are a real, user-creatable entity (`teams.csv` — see [DATA_MODEL.md](./DATA_MODEL.md)), not the hardcoded 4-value list earlier phases used.

### `GET /api/teams`

Any authenticated role.

**Response 200**
```json
[
  { "team_id": "team-a", "name": "Team A", "created_at": "2026-08-13T00:00:00", "member_count": 6 },
  { "team_id": "9c1e...", "name": "Solo Team", "created_at": "2026-08-19T10:02:00", "member_count": 1 }
]
```

Sorted by `name`. `member_count` is a plain `users.csv` count per `team_id` — this is a roster count, not a survey-response query, so it does not touch `survey_responses.csv` and is not subject to the k-anonymity guard (compare `GET /api/surveys/{id}/teammates`, which reads `users.csv` the same way for the same reason).

### `POST /api/teams`

Any authenticated role — creating a team row alone grants no data visibility; every aggregate still gates on `MIN_N` over `survey_responses.csv`, never on `teams.csv`/`users.csv` membership.

**Request** — `{ "name": "Solo Team" }`

**Response 201** — `{ "team_id": "9c1e...", "name": "Solo Team", "created_at": "2026-08-19T10:02:00" }`

**Response 409** — `{"error": "A team with that name already exists"}`. Checked case-insensitively, the same convention `POST /api/auth/signup` already uses for email.

This endpoint only ever writes `teams.csv`. To create a team and immediately join it, the frontend calls this, then `PATCH /api/auth/me/team` (§ 1) with the returned `team_id` — two calls, not one atomic operation, because no service other than `AuthService` has ever written `users.csv`; see [DATA_MODEL.md](./DATA_MODEL.md)'s `teams.csv` section for the reasoning.

---

## 4. Metrics — `/api/metrics`

Every endpoint here takes `survey_id`, applies the scope mask, then applies the k-anonymity guard **last** — whether an aggregate is safe depends on how many rows survived filtering.

### The suppression response

Any metrics endpoint may return this in place of values:

```json
{ "suppressed": true, "reason": "Fewer than 4 responses in this group", "n": 2 }
```

Return HTTP 200, not an error — suppression is a normal outcome, and the widget renders a message rather than an error state.

### `GET /api/metrics/kpis`

Query: `survey_id`, `team_id` (optional), `round` (optional).

```json
{
  "round": 3,
  "n": 6,
  "metrics": [
    { "key": "s1.cognitive_load", "label": "Cognitive Load & Stress Level",
      "value": 68.0, "n": 6, "delta_vs_previous_round": 12.5, "direction": "lower_is_better" },
    { "key": "s1.overall_productivity", "label": "Overall Productivity",
      "value": 55.0, "n": 6, "delta_vs_previous_round": null, "direction": "higher_is_better" }
  ]
}
```

- `value` is the mean over the **latest round present in the filtered data**, not the global max round.
- `delta_vs_previous_round` is `null` when there is no previous round. The frontend renders `null` as `—`. **Never send `0` for "no previous data"** — zero means "no change", which is a different claim.
- `direction` is carried so the frontend can colour the delta correctly. The value itself is never inverted.

### `GET /api/metrics/disc`

Query: `survey_id`, `team_id` (optional), `round` (optional).

```json
{
  "available": true,
  "n": 6,
  "dimensions": { "D": 62.5, "I": 48.0, "S": 71.0, "C": 80.5 },
  "shares":     { "D": 23.6, "I": 18.1, "S": 26.8, "C": 30.4 },
  "primary_style": "C",
  "caveat": "Indicative only — two items per dimension is a thin instrument, not a validated DISC assessment."
}
```

For `s2`, which has no DISC items:

```json
{ "available": false, "reason": "DISC is not collected in this survey" }
```

Both `dimensions` and `shares` are returned — see [DATA_MODEL.md](./DATA_MODEL.md) § 8 for why they are not interchangeable. `primary_style` is `"D/C"` on a tie.

### `GET /api/metrics/me`

Query: `survey_id`.

**The only endpoint in the system that returns one person's data**, and it returns only the caller's own. It pseudonymizes the caller's `user_id` server-side and looks up that subject. There is no parameter for choosing whose data to fetch, by design.

```json
{
  "round": 3,
  "dimensions": { "D": 70.0, "I": 55.0, "S": 45.0, "C": 85.0 },
  "primary_style": "C",
  "metrics": [ { "key": "s1.cognitive_load", "label": "...", "value": 75.0 } ]
}
```

No k-anonymity guard applies — you are always allowed to see yourself.

### `GET /api/metrics/evolution`

Query: `survey_id`, `team_id` (optional), `metrics` (comma-separated keys).

```json
{
  "rounds": [1, 2, 3],
  "series": [
    { "key": "s1.overall_productivity", "label": "Overall Productivity",
      "values": [52.0, null, 55.0], "n_per_round": [6, 0, 6],
      "direction": "higher_is_better" }
  ]
}
```

- `rounds` are **ordinal categories**, not dates. `submitted_at` is ingest time and unreliable for this.
- A round with no data is `null` in `values`, never `0`. The chart uses `spanGaps: false` so it renders as a gap.
- `n_per_round` supports the "display n on every aggregate" rule — a reader can see when two points are not comparable.
- Rounds where `n < MIN_N` are returned as `null` with their true `n`.

### `GET /api/metrics/disparity`

Query: `survey_id`, `metric` (a single key), `round` (optional).

```json
{
  "metric": { "key": "s1.cognitive_load", "label": "Cognitive Load & Stress Level",
              "direction": "lower_is_better" },
  "round": 3,
  "teams": [
    { "team_id": "team-c", "label": "Team C", "value": 78.0, "n": 6, "is_own_team": false },
    { "team_id": "team-a", "label": "Your team", "value": 57.0, "n": 6, "is_own_team": true }
  ],
  "overall_mean": 65.0,
  "spread": 21.0,
  "flagged": true,
  "caption": "Biggest gap: Cognitive Load & Stress Level, 21 pts"
}
```

One metric at a time, chosen by dropdown — simpler to read and to build than multi-metric grouping.

`spread` and `flagged` are the substance of this widget. Without them it is a bar chart that does not answer the question it is named after.

**Scope behaviour:**

| Role | `teams[].label` |
|---|---|
| `stakeholder`, `super_user` | Real team names |
| `team_member` | Own team is `"Your team"`; every other team is `"Team A"`, `"Team B"`, … assigned in value order so the labels carry no identity |

Teams with `n < MIN_N` are omitted entirely and counted in a `suppressed_teams` integer.

---

## 5. Charts — `/api/charts`

### `POST /api/charts/resolve`

Any role. **The single place any chart gets its data** — default widgets and AI-generated charts alike.

**Request** — a `ChartSpec` (see [AI_SPEC.md](./AI_SPEC.md)):
```json
{
  "title": "Cognitive load by team",
  "type": "bar",
  "metrics": ["s1.cognitive_load"],
  "group_by": "team",
  "aggregate": "mean",
  "filters": { "team_ids": [], "rounds": [3] }
}
```

**Response 200**
```json
{
  "labels": ["Team A", "Team B", "Team C"],
  "datasets": [ { "label": "Cognitive Load & Stress Level", "data": [57.0, 60.0, 78.0] } ],
  "meta": { "n": 18, "suppressed": false, "empty_reason": null, "y_axis": "0-100",
            "direction": "lower_is_better" }
}
```

Three outcomes the caller must handle, all HTTP 200:

| Outcome | Response |
|---|---|
| Normal | `datasets` populated, `meta.suppressed` false |
| Too few responses | `meta.suppressed: true`, `datasets: []` |
| No rows after filtering | `datasets: []`, `meta.empty_reason: "No responses match these filters"` |

The empty case matters: Chart.js given empty data paints a blank canvas that looks exactly like a crash, so the resolver must say *why* it is empty and the frontend must render that.

**The scope mask is applied here, after validation, and `spec.filters` is never trusted as a security boundary.** A spec requesting another team's data is silently narrowed to what the caller may see — not rejected, narrowed, so an AI-generated spec that overreaches still produces a useful chart.

Series are capped at `config.MAX_SERIES` (12). Beyond that, the resolver truncates and sets `meta.truncated: true`.

### `GET /api/charts`

Query: `survey_id`, `page` (optional). Returns the caller's saved charts, ordered by `position`.

```json
[ { "chart_id": "c-1", "title": "Cognitive load by team", "page": "overview", "position": 3,
    "spec": { }, "source_prompt": "compare cognitive load across teams",
    "created_at": "2026-08-13T19:12:00" } ]
```

### `POST /api/charts`

Saves a chart to a page. Body: `{survey_id, page, title, spec, source_prompt}`. Returns the created row with its `chart_id` and assigned `position`.

### `DELETE /api/charts/{chart_id}`

Deletes a saved chart. A user may delete only their own; `super_user` may delete any.

### `PATCH /api/charts/reorder`

Rewrites `position` for every chart on a page after a drag-and-drop reorder (Phase 7). A bulk operation, not a per-chart move — the client always sends the complete new order.

**Request**
```json
{ "survey_id": "s1", "page": "dashboard", "chart_ids": ["c-3", "c-1", "c-2"] }
```

`chart_ids` must be exactly the set of chart ids the caller already has on that survey+page (own charts only, unless `super_user`) — just reordered. `position` becomes each id's index in the given list.

**Response 200** — `{"reordered": true}`

**Response 400** — the given `chart_ids` set doesn't match the caller's existing charts for that page (a stale client, or an id belonging to someone else's chart).

---

## 6. AI — `/api/ai`

Full detail in [AI_SPEC.md](./AI_SPEC.md). Endpoint shapes only here.

**Every one of these must degrade gracefully when `NVIDIA_API_KEY` is unset.** They return `{"error": "AI is not configured", "configured": false}` with HTTP 200, and the rest of the dashboard keeps working. The key is checked lazily at call time, never at import — a missing key must not prevent the app from starting.

### `POST /api/ai/customize`

Any role.

**Request** — `{"prompt": "compare cognitive load across teams", "survey_id": "s1", "page": "overview"}`. The prompt is capped at 500 characters.

**Response 200, success**
```json
{
  "ok": true,
  "chart_spec": { },
  "chart_id": "c-7",
  "resolved": { "labels": [], "datasets": [], "meta": {} }
}
```

**Response 200, failure** — `{"ok": false, "error": "Could not build a chart from that request", "detail": "..."}`.

Failure is a normal outcome, not an exception. The frontend shows the message and keeps the prompt text so the user can rephrase rather than retype.

### `GET /api/ai/insights`

Query: `survey_id`, `team_id` (optional), `round` (optional).

```json
{
  "bullets": [
    "Cognitive load rose 12 points for Team C between rounds 2 and 3, the largest single move.",
    "Productivity and confidence moved together across all teams, which usually means..."
  ],
  "generated_at": "2026-08-13T18:40:00",
  "cached": true
}
```

Served from `ai_insights_cache.json` so a page load never blocks on the model.

### `POST /api/ai/insights/refresh`

Forces regeneration for the given scope and updates the cache.

### `GET /api/ai/debug`

**`super_user` only.** Returns the last N raw model responses from `backend/data/ai_debug.log`, for diagnosing prompt failures.

---

## 7. Health — `/api/health`

Public. `{"status": "ok", "ai_configured": true, "surveys": ["s1", "s2"]}`.

The frontend shell calls this in Phase 0 to prove the two halves talk to each other before any real feature exists.

---

## 8. Role summary

| Endpoint | `team_member` | `stakeholder` | `super_user` |
|---|---|---|---|
| `POST /auth/signup` | Public — creates the caller a `team_member` account, team optional (Phase 8) | Public | Public |
| `PATCH /auth/me/team` (Phase 8) | ✅ — own row only | ❌ | ❌ |
| `POST /auth/login`, `GET /auth/me` | ✅ | ✅ | ✅ |
| `GET /teams`, `POST /teams` (Phase 8) | ✅ | ✅ | ✅ |
| `GET /surveys`, `GET /surveys/{id}/schema` | ✅ | ✅ | ✅ |
| `POST /surveys/{id}/responses` | ✅ — requires a team (Phase 8: `require_team()`) | ✅ | ✅ |
| `POST /surveys/{id}/upload` | ✅ — requires a team (Phase 8); own `team_id` forced onto every row | ❌ | ✅ — CSV's own team column trusted |
| `GET /metrics/kpis`, `/disc`, `/evolution` | Own team only (empty set if no team) | All teams | All teams |
| `GET /metrics/me` | Own data | Own data | Own data |
| `GET /metrics/disparity` | Own team named, others anonymized | All named | All named |
| `POST /charts/resolve` | Scoped | All teams | All teams |
| `GET`/`POST`/`DELETE`/`PATCH .../reorder /charts` | Own charts | Own charts | Any chart |
| `POST /ai/customize`, `GET /ai/insights` | Scoped | Scoped | Scoped |
| `GET /ai/debug` | ❌ | ❌ | ✅ |

**Note what is absent from every row: an endpoint that returns a named individual's responses.** There isn't one, at any role. See [DATA_MODEL.md](./DATA_MODEL.md) § 6.
