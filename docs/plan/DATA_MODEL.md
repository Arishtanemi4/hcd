# DATA_MODEL.md — schema, storage, anonymity, and math

Everything about how survey data is described, stored, protected, and turned into numbers.

Read [PLAN.md](./PLAN.md) first for context.

---

## 0. Open assumptions — read before Phase 1

The source document, `docs/surveys/SURVEY_EXAMPLE.md`, lists question labels and nothing else. No scales, no scoring rules, no DISC labels. These five items are therefore **assumptions, not facts**. They are gathered here rather than scattered through the document so they can be corrected in one place.

| # | Assumption | Impact if wrong | Blocking? |
|---|---|---|---|
| 1 | **No answer scale is documented for either survey.** Survey 2 is modeled as 1–10, still `"assumed": true`. **Survey 1 was corrected 2026-08-20**, from a guessed 1–5 Likert to a 0–10 scale (`"kind": "scale0to10"`), after the first real (non-synthetic) Survey 1 upload surfaced the guess was wrong — see STATUS.md's decisions log. Still flagged `"assumed": true`: 0–10 is what one 10-respondent file's value range shows, not a confirmed instrument spec. | Every displayed number is on the wrong scale. Recoverable: change one `scale` block in `survey_schema.json` and re-run normalization; raw values are stored unmodified. | No — upload validation will surface the truth by rejecting out-of-range values, which is exactly how survey 1's correction was found. |
| 2 | **`s2.personal_style` and `s2.preferred_working_culture` have no documented option list.** They are modeled as categorical with placeholder options. | The survey form offers wrong choices and the working-style widget shows meaningless categories. | **Yes — confirm with the project owner before Phase 1.** |
| 3 | **The DISC pairing of survey 1 Q8–Q15 is inferred from question wording**, not stated in the source. | The DISC profile measures something other than what it claims. | No, but the caveat text on the widget is mandatory (see [FRONTEND_SPEC.md](./FRONTEND_SPEC.md)). |
| 4 | **Survey 1's `Id` column may be a person identifier or a form auto-increment.** If it is a submission id, per-person evolution is impossible for historical uploads. | Evolution for uploaded survey-1 data becomes group-level only. | No — the upload UI asks which column, if any, identifies the person. In-app submissions always have a stable subject. |
| 5 | **`Unnamed: 16` in survey 2 is dropped.** It is a pandas placeholder for a blank spreadsheet column, not a question. | A real question is being discarded. | No, but if the original export is available, check it. |

---

## 1. `backend/data/survey_schema.json` — the single source of truth

One file describes both surveys. It has three consumers:

1. The React survey form, which renders inputs from it.
2. The metric catalog handed to the LLM, which is built from it at request time.
3. The CSV upload mapper, which matches spreadsheet columns to item keys through it.

Keeping one file rather than three hardcoded lists is the one abstraction in this project that clearly earns its cost — it is what stops the form, the AI, and the importer from drifting apart.

### Shape

```json
{
  "schema_version": 1,
  "surveys": {
    "s1": {
      "survey_id": "s1",
      "title": "MSc Data Science — Team Psychology & Cognitive Load",
      "source": "docs/surveys/SURVEY_EXAMPLE.md — Sample Questions 1",
      "rating_model": "self",
      "scale": {
        "kind": "likert5",
        "min": 1,
        "max": 5,
        "labels": ["Very low", "Low", "Moderate", "High", "Very high"],
        "assumed": true
      },
      "items": [
        {
          "key": "s1.domain_knowledge",
          "label": "Domain Knowledge: How well you understand the problem statement and its underlying domain.",
          "section": "Team Health",
          "type": "likert",
          "direction": "higher_is_better",
          "concept": "domain_knowledge",
          "disc_dimension": null
        }
      ]
    },
    "s2": {
      "survey_id": "s2",
      "title": "ProjectHack 27 — Team Cognitive Load & AI Readiness",
      "source": "docs/surveys/SURVEY_EXAMPLE.md — Sample Questions 2",
      "rating_model": "peer",
      "scale": { "kind": "rating10", "min": 1, "max": 10, "labels": [], "assumed": true },
      "items": []
    }
  }
}
```

### Field rules

**`key` — survey-scoped, always.** `s1.cognitive_load` and `s2.cognitive_load` are different metrics that happen to share a name. Different wording, different scale, different population, different rating model. Never write a key without its survey prefix, and never let the two merge.

**`concept` — the opt-in bridge.** An optional shared tag, e.g. both cognitive-load items carry `"concept": "cognitive_load"`. Cross-survey comparison becomes possible *when someone deliberately asks for it*, and only when both scales normalize cleanly. This is one string field, not a mapping layer — resist the urge to grow it into one.

**`type` — one of five values.** Not everything is a Likert item:

| `type` | Meaning | Examples |
|---|---|---|
| `likert` | A numeric rating on the survey's scale. Goes in `value_num`. | `s1.domain_knowledge`, `s2.wellbeing` |
| `categorical` | A single choice from a fixed list. Goes in `value_text`. Requires an `options` array. | `s2.personal_style` |
| `text` | Free text. Goes in `value_text`. Never charted. | (none currently) |
| `meta` | Identity or grouping data, not an answer. Consumed at ingest, never stored as a response row. | `Id`, `group number`, `Rater`, `Person`, `Team` |
| `ignore` | Known junk. Ingest drops it and logs that it did. | `Unnamed: 16` |

The `ignore` type exists so that dropping a column is a **visible, recorded decision** rather than something that silently happens.

**`direction` — `higher_is_better` or `lower_is_better`.** This replaces reverse-coding. See § 4.

**`scale.assumed`** — `true` means the source document specified no scale and this is a guess. Upload validation rejects out-of-range values, naming the offending row and column, which is how the real scale will be discovered.

### Why there is no `reverse_coded` field

The obvious design is to store a `reverse_coded: true` flag on Cognitive Load and AI Anxiety, then flip the value when reading. **Do not do this.**

Storing a transform *and* applying it on read is the single most reliable way to produce a dashboard that says the opposite of the truth. It breaks the moment two code paths both apply the flip — the metrics service and the chart resolver, say — and a double-flip looks exactly like correct data, so nobody notices.

Instead:

- **Always store the raw value.** A cognitive load of 4 is stored as 4.
- **Carry `direction` on the item** and use it only at the presentation layer: colour the KPI delta red when load rises, label the axis "higher = more load".
- If a composite index is ever genuinely needed, derive it as a **differently named** metric (`cognitive_headroom = 100 - cognitive_load`) so it can never be confused with the raw one.

---

## 2. Survey 1 — `s1`

Self-report. Every row has `rater_id == subject_id` and `rating_type == "self"`. Scale: 0–10 (`scale0to10`, assumed — corrected 2026-08-20 from an earlier 1–5 guess, see § 0 assumption 1).

### Section: Team Health

| `key` | Source question | `direction` | `concept` |
|---|---|---|---|
| `s1.domain_knowledge` | Domain Knowledge: how well you understand the problem statement and its underlying domain | higher_is_better | `domain_knowledge` |
| `s1.teamwork_collaboration` | Teamwork & Collaboration: how well your team is gelling — communication, mutual support, sense of direction | higher_is_better | `collaboration` |
| `s1.cognitive_load` | Cognitive Load & Stress Level: how burdened you feel by the complexity of the project | **lower_is_better** | `cognitive_load` |
| `s1.problem_solving_confidence` | Problem-Solving Confidence: how confident you feel in your group's ability to solve the problem statement | higher_is_better | `confidence` |
| `s1.overall_productivity` | Overall Productivity: how productive you feel towards working on this project | higher_is_better | `productivity` |

### Section: Working Style (DISC)

**This mapping is inferred from the question wording. The source survey does not label these items with DISC dimensions.** It is the project's working assumption and it must be stated wherever DISC results are shown.

| `key` | Source question | `disc_dimension` |
|---|---|---|
| `s1.style_take_charge` | How much do you take charge and push for fast decisions in this team? | **D** |
| `s1.style_challenge_directly` | How comfortable are you challenging others' ideas or pushing back directly? | **D** |
| `s1.style_persuade_rally` | How much do you rely on persuading, energizing, or rallying others to get things done? | **I** |
| `s1.style_brainstorm_aloud` | How much do you enjoy brainstorming out loud and building enthusiasm in the group? | **I** |
| `s1.style_prioritize_harmony` | How much do you prioritize harmony and avoid unnecessary conflict in the team? | **S** |
| `s1.style_prefer_steady` | How much do you prefer steady, predictable progress over sudden change? | **S** |
| `s1.style_focus_accuracy` | How much do you focus on accuracy, process, and getting the details right? | **C** |
| `s1.style_data_before_deciding` | How much do you prefer having data or a clear process before deciding, over improvising? | **C** |

All eight are `type: likert`, `direction: higher_is_better` (a style is not good or bad), `concept: null`.

### Meta columns

`Id` and `group number` are `type: meta`. `group number` maps to `team_id`. `Id` maps to `subject_id` **if** the project owner confirms it identifies a person (open assumption 4).

---

## 3. Survey 2 — `s2`

**Peer-rated.** Rows carry a `rater_id` different from `subject_id` and `rating_type == "peer"`. Scale: rating10 (assumed).

### Section: Wellbeing

| `key` | Source column | `direction` | `concept` |
|---|---|---|---|
| `s2.wellbeing` | Wellbeing | higher_is_better | `wellbeing` |
| `s2.team_access` | Team Access | higher_is_better | — |
| `s2.productivity` | Productivity | higher_is_better | `productivity` |
| `s2.balance` | Balance | higher_is_better | — |
| `s2.cognitive_load` | My level of cognitive load | **lower_is_better** | `cognitive_load` |

### Section: Team Effectiveness

| `key` | Source column | `direction` |
|---|---|---|
| `s2.capacity` | Capacity of the team | higher_is_better |
| `s2.capability` | Capability of the team | higher_is_better |
| `s2.collaboration` | Collaboration within the team | higher_is_better |
| `s2.safe_challenge` | Ability to challenge decisions and actions safely | higher_is_better |

`s2.collaboration` carries `concept: "collaboration"`.

### Section: AI Readiness

| `key` | Source column | `direction` |
|---|---|---|
| `s2.ai_anxiety` | Level of anxiety towards AI | **lower_is_better** |
| `s2.ai_knowledge` | Level of knowledge of AI | higher_is_better |
| `s2.ai_business_usage` | Business usage of AI | higher_is_better |
| `s2.ai_training` | Level of training and support received wrt AI | higher_is_better |
| `s2.ai_experiment` | Opportunity to experiment and innovate with AI | higher_is_better |
| `s2.ai_career_importance` | Importance to you in your career | higher_is_better |

### Section: Working Style

| `key` | Source column | `type` |
|---|---|---|
| `s2.personal_style` | Personal Style | `categorical` |
| `s2.preferred_working_culture` | Preferred Working Culture | `categorical` |

Both need an `options` array. **The source gives none** — see open assumption 2.

### Meta and ignored

| Source column | Handling |
|---|---|
| `Rater` | `meta` → hashed into `rater_id` |
| `Person` | `meta` → hashed into `subject_id` |
| `Team` | `meta` → `team_id` |
| `Unnamed: 16` | `ignore` — a pandas placeholder for a blank spreadsheet column |

### DISC does not exist in survey 2

Do not map `s2.personal_style` onto DISC. It is a single categorical field, and inferring a four-dimensional profile from it is unsupported. The DISC widget is **survey-gated**: when no item in the selected survey carries a `disc_dimension`, it renders a working-style distribution instead.

---

## 4. The response table — long format

`backend/data/survey_responses.csv`, eleven columns, permanently:

| Column | Type | Notes |
|---|---|---|
| `response_id` | str | uuid4. One per submitted answer row. |
| `survey_id` | str | `s1` or `s2`. |
| `subject_id` | str | Pseudonym of the person being *rated*. |
| `rater_id` | str | Pseudonym of the person *doing* the rating. Equals `subject_id` for self-report. |
| `rating_type` | str | `self` or `peer`. |
| `team_id` | str | The only identifiable grouping. |
| `round` | int | Assigned at ingest — see § 5. |
| `submitted_at` | ISO datetime | Ingest time. Useful for auditing, **not** for the x-axis of the evolution chart. |
| `item_key` | str | e.g. `s1.cognitive_load`. |
| `value_num` | float | Numeric answers. Null for categorical/text. |
| `value_text` | str | Categorical and text answers. Null for numeric. |

### Why long and not wide

Wide format — one column per question — is the intuitive choice and it is the wrong one here. The reasoning matters, because someone will want to change it:

- **The two surveys have disjoint item sets.** Wide becomes a sparse union table of ~35 columns, mostly `NaN` on any given row, and adding a third survey is a schema migration. Long absorbs a third survey with no structural change at all.
- **DISC is one chain in long format**: filter to items carrying a `disc_dimension`, join the schema, `groupby(["subject_id", "disc_dimension"]).value_num.mean()`. In wide format it needs a hardcoded eight-column-to-four-dimension dictionary that has to be kept in sync with the schema by hand.
- **Evolution is already the right shape**: `groupby(["round", "item_key"]).value_num.mean()` is exactly what a line chart wants. From wide you would `melt()` first — that is, convert to long on every single request.
- **Disparity is one line**: `groupby(["team_id", "item_key"]).value_num.mean().unstack()` produces a team × metric matrix, which is directly a grouped bar chart.
- **The decisive one — the chart spec resolver.** Over a long frame, `spec.metrics` is an `.isin()` mask and `spec.group_by` is a groupby key. The resolver is about fifteen lines and is *identical for every chart type*. Over a wide frame, spec metrics are dynamic column names, so the resolver needs per-metric existence checks and a melt before it can do anything. A spec-driven system over a wide table spends all its time fighting the table.
- **Mixed types stay clean.** Splitting `value_num` from `value_text` keeps the categorical working-style items from turning the numeric columns into `object` dtype.
- **Partial completions are missing rows, not `NaN` cells** — so `count` is honest for free, which the k-anonymity guard depends on.

**The cost, stated honestly:** the file is roughly fifteen times taller and unreadable in Excel. The mitigation is § 5 — every uploaded file is kept verbatim, which preserves both the audit trail and a human-readable copy.

---

## 5. Ingest

### `round` is assigned, not read

Neither survey contains a date or round column. Anything time-shaped in the source is absent, and `submitted_at` only records when data reached the system, which for a historical upload is meaningless.

So:

- **CSV upload requires a round label** as a form field alongside the file. It is not optional and there is no default.
- **Form submissions** get the currently open round from `config.py`.
- The evolution chart plots `round` as an **ordinal category**, never a date.

### Raw files are kept

Every uploaded file is written verbatim to `backend/data/raw/{timestamp}_{original_name}.csv` **before** any parsing. This is the audit trail, the human-readable copy that offsets long format, and the thing that makes a bad import recoverable.

### The upload pipeline

```
uploaded file
  ├─► saved verbatim to data/raw/
  ▼
map columns to item keys via survey_schema.json
  ├─► unmapped column?  -> reported in `errors`, row still processed
  ├─► type `ignore`?    -> dropped, and logged that it was dropped
  ▼
pseudonymize identity columns  (Rater/Person/Id -> HMAC, originals discarded)
  ▼
validate every value against the survey's scale
  ├─► out of range? -> row rejected with {row, column, reason}
  ▼
melt to long format, attach round + submitted_at
  ▼
append to survey_responses.csv
```

Returns `{rows_added, rows_rejected, errors: [{row, column, reason}]}`. Errors name the row and column — an import that fails with "invalid value" and no location is not debuggable.

**Team scoping, Phase 7:** the diagram's column-mapping step resolves a `team_id` from the CSV's own team meta column (`group number`/`Team`) only when the caller is `super_user`. For a `team_member` caller — newly allowed to upload as of Phase 7 — that resolved value is discarded and every row's `team_id` is overwritten with the caller's own `scope.team_id` instead. This is enforced in the service, after column mapping and before the melt-to-long step, so a `team_member` cannot use the upload path to write data under a different team's name.

**Team required, Phase 8:** since signup no longer guarantees a `team_member` has a `team_id` (decision 14), a new `require_team()` dependency 403s a team-less `team_member` before this pipeline ever runs, on both `/upload` and `/responses`. Without this gate, `forced_team_id`/`team_id` above would silently write rows with `team_id=""` — a value that round-trips to `NaN` and, per every scope filter in this app being equality-based, could never be found or displayed again. A team-less caller must join or create a team (`GET`/`POST /api/teams`, `PATCH /api/auth/me/team` — see § 7's `teams.csv`) before either intake route accepts anything from them.

**Standalone processing (Phase 8, confirming an existing property, not a new one):** once a `team_member` has a team, uploading a CSV under it gives that team full, non-suppressed KPIs/DISC/evolution/disparity/AI-insights the moment the CSV contains `MIN_N` (4) or more respondents' worth of rows — regardless of how many `users.csv` accounts reference that `team_id`. Every aggregate in this system already gates on the distinct-respondent count *in `survey_responses.csv`*, never on `users.csv` row count (see § 6 rule 5), so a lone uploader whose teammates haven't signed up yet already gets the full pipeline's output today. The one thing that had to be fixed for this to hold once teams are user-created is the label-resolution bug noted under `teams.csv` above — without it, that team's data would compute correctly but display under a garbled name.

---

## 6. Anonymity rules

Locked decision 7: **respondents are anonymous; only the team is identifiable.** These eight rules implement it. No widget, endpoint, or chart may contradict them.

### 1. Identities are pseudonyms, never user ids

```python
def pseudonymize(identity: str, survey_id: str) -> str:
    """Turns a person's real identifier into a stable, non-reversible pseudonym.
    The same person in the same survey always gets the same value, which is what
    makes tracking someone across survey rounds possible without ever storing who
    they are."""
    msg = f"{identity}:{survey_id}".encode()
    return hmac.new(HCD_SECRET.encode(), msg, hashlib.sha256).hexdigest()[:12]
```

Stable per person per survey — so evolution works. Not reversible by any client, and not reversible at all without `HCD_SECRET`.

### 2. `users.csv` is never joined to *responses*

Two exceptions, neither of which joins `users.csv` to `survey_responses.csv`: `GET /api/metrics/me`, which pseudonymizes the **caller's own** user id server-side and looks up only that subject; and `GET /api/surveys/{id}/teammates`, a same-team roster listing used by the peer-rated form's "who are you rating" picker — it reads `users.csv` for names, never joins it against response rows. No code path joins the two *tables* (identity and response data) together.

### 3. No endpoint returns per-respondent rows — including to `super_user`

The admin response table shows pseudonymized ids only. This overrides the usual "admin sees everything" instinct, and it is the rule most likely to be broken by accident.

### 4. `ChartSpec.group_by` has no `person` value

Allowed values are `team`, `round`, `none`, enforced by a pydantic `Literal`. The LLM therefore *structurally cannot* request a per-person breakdown — this is a type-level guarantee, not a prompt instruction that a model might ignore.

### 5. k-anonymity guard: `MIN_N = 4`

Any aggregate computed over fewer than four responses is suppressed. The API returns:

```json
{ "suppressed": true, "reason": "Fewer than 4 responses in this group", "n": 2 }
```

and the widget renders "Not enough responses to display this anonymously."

**Why 4 and not 3.** MSc project groups are four to six people. In a team of three, a member who knows their own answer can bound the other two tightly; in a team of two, the average plus your own answer *is* the other person's answer, exactly. Four is the smallest threshold that leaves real ambiguity at this team size. It lives in `config.py` as `MIN_N` so it can be raised.

### 6. Display `n` on every aggregate

Differencing across rounds leaks membership: a team of five in round 1 and four in round 2 exposes the departed member through the delta. A full defence (suppressing unstable comparisons) is out of scope for v0. The minimum mitigation is to **show `n` on every aggregate value and every point on the evolution chart**, so a reader can see when a comparison is not like-for-like. Document the limitation in the UI footnote.

### 7. Peer ratings need at least three raters

Survey 2 ratings of a subject are shown only when aggregated over **three or more raters**, and rater identity is never exposed to anyone at any role. "Who rated my Capability 2 out of 10" is corrosive to a team and there is no legitimate view that needs it.

### 8. Pseudonymization happens before anything touches disk

In the upload pipeline, `Rater`, `Person`, and `Id` are hashed and the originals discarded **in memory**, before the long-format rows are written. The only place a real name exists is the verbatim file in `data/raw/`, which is never served over the API.

### Phase 8 fix: the scope filter must not skip on an empty `team_id`

`MetricsService.kpis()`/`disc()`/`evolution()` each compute `effective_team_id = team_id if scope.can_see_all_teams else scope.team_id`, then `if effective_team_id: df = df[df["team_id"] == effective_team_id]`. Before Phase 8 this was safe — a `team_member`'s `scope.team_id` was never empty, since signup always assigned one. Once signup can leave `team_id == ""` (decision 14), `if effective_team_id:` is falsy for that caller and the filter is **skipped entirely** — a team-less `team_member` would see every team's aggregated data, not their own empty set. This directly contradicts rule 5 above (the k-anonymity guard's job is to hide small groups, not to be bypassable by having none). The fix: branch on `scope.can_see_all_teams` first — only that branch may skip the filter on a falsy value (the legitimate "no `team_id` query param" case for `stakeholder`/`super_user`); the `team_member` branch filters unconditionally to `scope.team_id`, even when `""`, which correctly matches zero rows.

---

## 7. Other data files

### `users.csv`

| Column | Notes |
|---|---|
| `user_id` | uuid4 |
| `name` | Display name |
| `email` | Login identifier |
| `salt` | Per-user, random, hex |
| `password_pbkdf2` | `pbkdf2_hmac("sha256", password, salt, 100_000)`, hex |
| `role` | `super_user` \| `stakeholder` \| `team_member` |
| `team_id` | The team whose data they may see. Blank (→ `NaN` on read, normalized to `""` by `_public_user()`) for `stakeholder`/`super_user`, and — as of Phase 8 — also blank for a `team_member` who hasn't joined or created a team yet. |

**Self-signup rows (Phase 7):** `POST /api/auth/signup` inserts a row here the same shape as any other — `role` is always `team_member`. No new columns are needed for signup; it reuses this exact schema.

**Phase 8:** `team_id` on the signup request becomes optional. When given, it must exist in `teams.csv` (422 otherwise); when omitted, the row is written with `""`, going through `_public_user()`'s existing NaN→`""` normalization exactly like an admin-role row already does — no new normalization code. `PATCH /api/auth/me/team` (§ below and [API_SPEC.md](./API_SPEC.md) § 1) is the only other writer of this column, letting a `team_member` join, switch, or first-set their team after signup.

### `teams.csv` (Phase 8)

| Column | Notes |
|---|---|
| `team_id` | uuid4 for a newly created team. The four pre-existing teams keep their literal `team-a`..`team-d` ids via a one-time migration (see below), so no existing `users.csv`/`survey_responses.csv` row needs rewriting. |
| `name` | Display name. Required, non-empty, case-insensitive-unique — same 409-on-duplicate convention `AuthService.signup()` already uses for email. |
| `created_by` | `user_id` of the creator. Blank for the four migrated legacy teams — nobody "created" them. |
| `created_at` | ISO datetime. |

Read/written through the existing `data_store.py` `read_table("teams")`/`write_table("teams", df)`/`append_rows("teams", [row])` — the same three functions every other flat file uses, no new abstraction (see § "One thing that is deliberately not a class" in [PLAN.md](./PLAN.md) § 4.3).

**`GET /api/teams`** lists every team (any role); **`POST /api/teams`** creates one (any role — creating a row here alone grants no data visibility, since every aggregate still gates on `MIN_N` over `survey_responses.csv`, never on `teams.csv`/`users.csv` membership). Neither endpoint touches `users.csv`; `PATCH /api/auth/me/team` is the separate call that assigns a caller's own `team_id`. Two calls rather than one atomic "create and join," because `POST /api/teams` only ever writes `teams.csv` and only `AuthService` has ever written `users.csv` — see [API_SPEC.md](./API_SPEC.md) for both endpoints' shapes.

**Team display names are always resolved via `teams.csv`, never parsed from the id.** Before Phase 8, `MetricsService._team_label()` and `ChartsService._anonymize_team_labels()` derived a label by string-splitting the id (`"team-a"` → `"Team A"`), which only ever worked because every id happened to be `team-<single letter>`. A dynamically created team's id is a uuid4 like every other id column in this app, so both functions now look the name up in `teams.csv` instead — this was a real, latent bug exposed the moment team ids stop being predictable strings.

**Migration:** `backend/tools/migrate_seed_teams.py` (Phase 8, mirrors `migrate_charts_page.py`'s shape) seeds `teams.csv` with `team-a`..`team-d` → `"Team A"`.."Team D"` if not already present, idempotent, run once before/alongside Phase 8 ships — every existing widget's team labels would otherwise render blank the moment the label-resolution functions above start depending on this file. `generate_synthetic_data.py` also gains a `make_teams()` writing the same four rows, so a from-scratch regenerate stays self-consistent too.

### `charts.csv`

| Column | Notes |
|---|---|
| `chart_id` | uuid4 |
| `owner_user_id` | Who created it |
| `survey_id` | Which survey it reads |
| `page` | Which left-sidebar page it belongs to |
| `position` | Integer sort order within the page |
| `title` | Display title |
| `spec_json` | The serialized `ChartSpec`, in one cell |
| `source_prompt` | The user's original words, kept so a chart can be explained later |
| `created_at` | ISO datetime |

`spec_json` contains commas and quotes. Write it with pandas' default quoting (`QUOTE_MINIMAL` with `"` as quotechar) and read it back with `pd.read_csv` defaults — do not hand-roll CSV serialization for this column.

**`position` becomes mutable in Phase 7.** Through Phase 6 it was append-only — assigned once at `save_chart()` time and never touched again. `PATCH /api/charts/reorder` (see [API_SPEC.md](./API_SPEC.md) § 5) now rewrites it in bulk after a drag-and-drop, for every chart on a page at once.

**`page` value migration (Phase 7):** "My Charts" was renamed "Dashboard", and the stored `page` value renames with it — existing rows with `page="my-charts"` must be updated to `page="dashboard"` in one pass before or alongside the frontend rename ships. Skipping this orphans every chart already saved to that page: they'd stop appearing under the new nav label with no error, since `GET /api/charts?page=dashboard` would simply return nothing for them.

### `ai_insights_cache.json`

Keyed by `f"{survey_id}:{team_id}:{round}"`, holding `{bullets, generated_at}`.

### There is no `dashboards.csv` in v0

A dashboard is an ordered list of charts, and `page` + `position` on `charts.csv` already expresses exactly that — Phase 7's drag-and-drop reorder writes through this same column, it doesn't need a new one. The left sidebar's pages (Overview, Team Health, Working Style, Comparison, Dashboard) are built into the frontend and need no persistence.

Add a dashboards table when — and only when — the project owner asks for user-created pages.

---

## 8. Metric math

### Normalization

Raw values are stored unmodified. Normalization happens in the metrics layer, so a 0–10 item and a 1–10 item can share an axis:

```python
def normalize(raw, scale):
    """Rescales a raw answer onto 0-100 so items measured on different scales can
    sit on the same chart axis. This never flips a value — direction is handled at
    the presentation layer, not here."""
    return (raw - scale["min"]) / (scale["max"] - scale["min"]) * 100
```

For scale0to10 (survey 1): 0 → 0, 5 → 50, 10 → 100. For rating10 (survey 2): 1 → 0, 10 → 100.

**Never invert inside this function.** See § 1.

### DISC, per subject (survey 1 only)

```
D = mean(normalize(style_take_charge),        normalize(style_challenge_directly))
I = mean(normalize(style_persuade_rally),     normalize(style_brainstorm_aloud))
S = mean(normalize(style_prioritize_harmony), normalize(style_prefer_steady))
C = mean(normalize(style_focus_accuracy),     normalize(style_data_before_deciding))
```

Each lands on 0–100. Team DISC is the mean of its subjects' dimension scores — average the dimensions, not the raw items, so a subject who skipped one item still contributes correctly.

### Two DISC outputs, for two different questions

| Output | Formula | Answers | Rendered as |
|---|---|---|---|
| **Dimension scores** | The 0–100 values above | "How strong am I on each dimension?" | Radar, axis pinned 0–100 |
| **Shares** | `dim / (D+I+S+C) * 100`, summing to 100 | "What is my mix?" | Doughnut |

Compute and return both. They are not interchangeable — someone scoring 90/90/90/90 and someone scoring 25/25/25/25 have identical shares and completely different profiles.

### Primary style

`argmax` of the four dimension scores. On a tie, show both joined by a slash (`"D/C"`) rather than picking arbitrarily.

### KPI value and delta

- **Value** = the mean over the **latest round present in the filtered data**, not the highest round number in the whole table. Filtering to one team can leave that team without data in the newest round; using the global max would then show an empty card.
- **Delta** = value minus the value for the previous round present in the same filtered set.
- **With no previous round, the delta is `"—"`, never `0`.** Zero means "no change", which is a different and false claim.

### Disparity spread

```
spread = max(team_means) - min(team_means)      # on the 0-100 scale
flagged = spread > DISPARITY_THRESHOLD          # default 20, in config.py
```

The spread is the point of the widget. A chart of team bars without this number is just bars — it does not answer "is there a disparity", which is what was asked for.

---

## 9. `config.py` constants

| Constant | Default | Meaning |
|---|---|---|
| `MIN_N` | `4` | k-anonymity threshold for any aggregate |
| `MIN_RATERS` | `3` | Minimum raters before a peer-rated aggregate is shown |
| `DISPARITY_THRESHOLD` | `20` | Spread (0–100 points) above which a metric is flagged |
| `MAX_SERIES` | `12` | Cardinality cap on a resolved chart |
| `CURRENT_ROUND` | `1` | The round new form submissions are filed under |
| `DATA_DIR` | `backend/data` | Root of the flat-file store |
| `HCD_SECRET` | from `.env` | HMAC key for pseudonymization and token signing |
