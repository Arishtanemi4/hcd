# PLAN.md — Human Centric Data (HCD)

**Status:** approved plan, not yet implemented.
**Audience:** the developer (or agent) who will build this app.

---

## 1. What we are building

**Human Centric Data (HCD)** is a dashboard web app over *psychological* data about project teams — cognitive load, wellbeing, collaboration quality, confidence, and DISC working style. The data does not come from tickets, commits, or timesheets. It comes from surveys the team members fill in about themselves and, in one instrument, about each other.

The premise is that a project manager who can see the team's cognitive state makes better decisions than one who can only see the burndown chart.

The app has four parts:

1. **A default dashboard** every team member sees on login — DISC profile, KPI cards, evolution tracker, inter-team disparity check, and AI insights.
2. **AI customization** — the user types a request in a right-hand sidebar ("compare cognitive load across teams"), and a new chart appears on the dashboard and persists.
3. **Survey intake** — three ways in: an admin CSV upload, an in-app survey form, and a synthetic data generator for development.
4. **Three roles** — super users (developers and partners), stakeholders (the client), and team members.

---

## 2. Document index

| Document | Read it for |
|---|---|
| **PLAN.md** (this file) | Architecture, stack, repo layout, roles, and the decisions everything else rests on. |
| [DATA_MODEL.md](./DATA_MODEL.md) | The survey schema, the response table, the anonymity rules, and every formula. |
| [API_SPEC.md](./API_SPEC.md) | Every endpoint, its request and response shape, and who is allowed to call it. |
| [AI_SPEC.md](./AI_SPEC.md) | The NVIDIA NIM integration, the `ChartSpec` contract, the system prompt, and the failure guards. |
| [FRONTEND_SPEC.md](./FRONTEND_SPEC.md) | Layout, routing, state, the single chart-rendering path, and each default widget. |
| [EXECUTE.md](./EXECUTE.md) | The phase-by-phase build order with acceptance checks. **Start here when you begin coding.** |
| [STATUS.md](./STATUS.md) | Progress tracker. Update it as you go. |

---

## 3. Locked decisions

These were decided with the project owner. Do not revisit them mid-build; if one turns out to be wrong, record the change in `STATUS.md` rather than silently diverging.

| # | Decision | Why |
|---|---|---|
| 1 | **The AI emits a validated JSON chart specification, never React code.** | Executing model-authored JSX in the browser is arbitrary code execution. See [AI_SPEC.md](./AI_SPEC.md) § "Why not generated React code" — this is a deliberate deviation from the original brief. |
| 2 | **Persistence in v0 is flat files** — CSV and JSON under `backend/data/`, read with pandas. | No database to install, and the data volume is small. The read/write surface is confined to `data_store.py`, so a later move to SQLite touches one module. |
| 3 | **Survey intake is all three routes**: admin CSV upload, in-app React form, synthetic generator. | The generator unblocks development, upload gets real historical data in, and the form makes the loop self-service. |
| 4 | **The LLM is NVIDIA NIM**, called through the OpenAI-compatible endpoint. | Base URL, API key, and model id come from `.env`, supplied by the project owner. |
| 5 | **Answer scales are configurable per survey** — 1–5 Likert, 1–10 rating, and 0–100 slider are all supported; everything normalizes to 0–100 for display. | The source survey document specifies no scale at all, so hardcoding one would bake in a guess. |
| 6 | **The two surveys stay fully separate.** Metric keys are survey-scoped (`s1.cognitive_load`, `s2.cognitive_load`); a survey picker in the UI switches between them. | They are different instruments with different wording, scales, and populations. Merging them is a psychometric error you cannot undo afterwards. |
| 7 | **Respondents are anonymous. Only the team is identifiable.** | This is a hard constraint from the project owner and it shapes the data model, the API, and every widget. See [DATA_MODEL.md](./DATA_MODEL.md) § "Anonymity rules". |
| 8 | **CSV upload is widened to `team_member` + `super_user`** (Phase 7); `stakeholder` stays view-only. A `team_member` caller's `team_id` is forced server-side to their own `scope.team_id` on every uploaded row — the CSV's team column is ignored for that role. | Letting a team self-serve their own survey data in speeds up intake, but the existing pipeline trusted the CSV's team column outright, which only ever a `super_user` could exploit. Once a non-admin can call it, that trust has to be scoped to "your own team only". |
| 9 | **Sign-up creates `team_member` accounts only**, picking a team from the same fixed team list the app already hardcodes. `stakeholder`/`super_user` stay admin-provisioned only (generator or manual `users.csv` edit). | Self-service account creation shouldn't be able to grant elevated visibility; every self-signed-up account starts with the most restricted role and a real team, same as any seeded team member. |
| 10 | **Dashboard chart reordering is a bulk operation** — the client sends the full ordered list of `chart_id`s for a page after a drag-and-drop, and one endpoint rewrites every affected row's `position`. | Matches how a drag-and-drop list naturally reports its result (a final order), and avoids N sequential move-up/move-down calls for one drag. |
| 11 | **"My Charts" is renamed "Dashboard"**, including its stored `page` key (`"my-charts"` → `"dashboard"`). Existing `charts.csv` rows are migrated once, not left on the old key. | A silent key rename would orphan every chart already saved to that page — real charts would stop appearing under the new nav label with no error. |
| 12 | **Team Health / Working Style / Comparison reuse the existing widgets, larger** — no new metrics endpoints. Team Health mounts `KpiCards`+`EvolutionTracker`; Working Style mounts `DiscProfile`; Comparison mounts `DisparityCheck`. | The backing data (`kpis`, `disc`, `evolution`, `disparity`) already exists and is already correct; these three pages were always meant to be "the same widgets, standalone" per § 1 LeftSidebar table in [FRONTEND_SPEC.md](./FRONTEND_SPEC.md), not a new data surface. |
| 13 | **Teams become a real entity (`teams.csv`)** (Phase 8), replacing the hardcoded `team-a`..`team-d` string enum. Any authenticated user may create one (`POST /api/teams`). This supersedes decision 9's "fixed team list" — decision 9 is left in place below for history, not rewritten. | The fixed 4-team list was always a placeholder. Real usage needs an open-ended number of teams, and the `data_store.py` CSV pattern already used for `users.csv`/`charts.csv` extends to teams with zero new abstraction. |
| 14 | **Sign-up no longer requires a team** (Phase 8). `POST /api/auth/signup`'s `team_id` becomes optional; a team-less `team_member` picks or creates one afterward via a new `/profile` page (`PATCH /api/auth/me/team` / `POST /api/teams`). This supersedes the team-picker half of decision 9. | Forcing a team choice before someone has even seen the app pushes the decision to the worst possible moment — a real first user arrives alone, often before the team their CSV upload would even reference exists yet. |
| 15 | **A `team_member` must have a team before uploading a CSV or submitting the in-app survey form** (Phase 8) — enforced server-side by a new `require_team()` dependency, not just hidden client-side. | Writing a response row with an empty `team_id` isn't "ungated," it's silently unrecoverable data — every metrics query filters `team_id` by equality, and a blank cell round-trips to `NaN`, matching nothing ever again. This has to be a hard, server-enforced precondition, the same way every other scope rule in this app is. |
| 16 | **A one-time migration seeds `teams.csv` with the four pre-existing teams** (Phase 8: `team-a`..`team-d`, `name="Team A".."Team D"`) before Phase 8's code ships. | Team display names (decision 17) now resolve via `teams.csv`; skipping the seed would blank out every existing widget's team labels for data that already exists. |
| 17 | **Team display names are always resolved via `teams.csv`, never parsed from the `team_id` string** (Phase 8). `MetricsService._team_label()`/`ChartsService._anonymize_team_labels()` stop doing `"team-a" → "Team A"` string-splitting. | That trick only ever worked because every team_id happened to be `team-<single letter>`; a user-created team's uuid4 id would produce a garbled label under the old code — a real, previously-latent bug decision 13's dynamic team creation exposes. |

---

## 4. Architecture

### 4.1 What "microservices" means here

`backend/CLAUDE.md` asks for a microservices architecture and says "call the services in main.py". Those two statements together describe **one FastAPI process with one router per service folder** — not separate processes, ports, containers, or an API gateway.

Build it that way. Each service folder holds:

- `service.py` — a class holding the logic, its dependencies, and its state.
- `routes.py` — an `APIRouter` that instantiates the service and exposes it over HTTP.

`main.py` imports each router and calls `app.include_router(...)`. That is the whole composition step.

This gives the isolation the instruction is after (each service owns its own folder, logic, and routes, and can be lifted out later) without the operational weight of real distributed services, which a flat-file v0 could not support anyway.

### 4.2 Repo layout

```
hcd/
├── CLAUDE.md                   # house rules
├── environment.yaml            # conda env "hcd"
├── requirements.txt            # kept in sync with environment.yaml
├── .env.example                # committed; .env is NOT
├── .gitignore
│
├── backend/
│   ├── main.py                 # FastAPI app; mounts every service router
│   ├── config.py               # .env loading, data paths, MIN_N, thresholds
│   ├── data_store.py           # read_table / write_table / append_rows
│   ├── data/
│   │   ├── raw/                # uploaded files kept verbatim (audit trail)
│   │   ├── survey_schema.json
│   │   ├── survey_responses.csv
│   │   ├── users.csv
│   │   ├── teams.csv           # Phase 8
│   │   ├── charts.csv
│   │   └── ai_insights_cache.json
│   ├── services/
│   │   ├── auth/               # login, tokens, require_role, require_team (Phase 8)
│   │   ├── surveys/            # schema serving, form submit, CSV upload
│   │   ├── teams/               # Phase 8 — list/create teams
│   │   ├── metrics/            # DISC, KPIs, evolution, disparity, scope + k-guard
│   │   ├── charts/             # spec -> Chart.js {labels, datasets} resolver
│   │   └── ai/                 # NIM client, prompt, spec validation, insights
│   └── tools/
│       ├── generate_synthetic_data.py
│       └── migrate_seed_teams.py   # Phase 8, one-time — seeds the four legacy teams
│
└── frontend/                   # Vite + React, plain JavaScript
    └── src/
        ├── main.jsx
        ├── App.jsx
        ├── theme.css
        ├── api/client.js       # fetch wrapper; attaches the bearer token
        ├── context/
        │   ├── AuthContext.jsx
        │   └── DashboardContext.jsx
        ├── layout/
        │   ├── MainLayout.jsx
        │   ├── TopNav.jsx
        │   ├── LeftSidebar.jsx
        │   └── RightSidebar.jsx
        ├── components/
        │   ├── charts/
        │   │   ├── SpecChart.jsx
        │   │   └── chartRegistry.js
        │   └── widgets/
        │       ├── DiscProfile.jsx
        │       ├── KpiCards.jsx
        │       ├── EvolutionTracker.jsx
        │       ├── DisparityCheck.jsx
        │       └── AiInsights.jsx
        └── pages/
            ├── Login.jsx
            ├── Signup.jsx           # Phase 7
            ├── Dashboard.jsx        # renamed from MyCharts.jsx (Phase 7) — reorderable, deletable saved charts
            ├── TeamHealth.jsx       # Phase 7
            ├── WorkingStyle.jsx     # Phase 7
            ├── Comparison.jsx       # Phase 7
            ├── Survey.jsx
            ├── Profile.jsx           # built in Phase 8 — join/create-team flow
            └── Admin.jsx
```

### 4.3 One thing that is deliberately *not* a class

`data_store.py` is a module of three functions — `read_table(name)`, `write_table(name, df)`, `append_rows(name, rows)` — not a `CsvStore` class.

A class here would be a single-use abstraction wrapping three pandas calls, which "Simplicity First" in the root `CLAUDE.md` forbids. The OOP instruction applies to the **services**, which genuinely hold state and dependencies (a schema, a NIM client, a scope). It does not mean every file needs a class.

### 4.4 Request flow

```
Browser
  │  fetch with Bearer token
  ▼
FastAPI router  ──► require_role() dependency ──► 401/403 on failure
  │
  ▼
Service class   ──► builds a `scope` from the caller's role + team
  │
  ▼
data_store.read_table("survey_responses")   (pandas DataFrame, long format)
  │
  ▼
metrics / charts service
  │  applies the scope mask, then the k-anonymity guard
  ▼
JSON response  ──► SpecChart renders it with Chart.js
```

The two things to notice, because they are where bugs and leaks come from:

- **The scope mask is applied inside the service, not at the route.** A route guard answers "may you call this endpoint"; the scope mask answers "which rows may you see". Both are needed.
- **The k-anonymity guard runs last**, after all filtering, because whether an aggregate is safe depends on how many rows survived the filters.

---

## 5. Stack

### Backend

| Package | Used for |
|---|---|
| `fastapi`, `uvicorn` | The app and the dev server. |
| `pandas`, `numpy` | Every read, aggregation, and metric. |
| `pydantic` (v2) | Request bodies and, critically, the `ChartSpec` contract. |
| `python-dotenv` | Loading `.env`. |
| `python-multipart` | CSV upload. |
| `itsdangerous` | Signed login tokens with an expiry — three lines, and better tested than a hand-rolled HMAC loop. |
| `openai` | The client for NVIDIA NIM's OpenAI-compatible endpoint. |

Password hashing uses stdlib `hashlib.pbkdf2_hmac("sha256", password, salt, 100_000)` with a per-user salt. **Do not use a bare SHA-256 of the password** — it is unsalted and trivially reversed with a rainbow table.

Install from conda-forge where possible; `openai` comes from pip. Per the root `CLAUDE.md`, **update `environment.yaml` and `requirements.txt` together** whenever a dependency changes.

### Frontend

| Package | Used for |
|---|---|
| `react`, `react-dom` (18) | Plain JavaScript, no TypeScript. |
| `vite` | Dev server and build. |
| `react-router-dom` | Routing. |
| `chart.js`, `react-chartjs-2` | Every chart. |
| `@dnd-kit/core`, `@dnd-kit/sortable` | Drag-and-drop chart reordering on the Dashboard page (Phase 7). |

**No Tailwind, no TypeScript, no component library.** Styling is plain CSS with custom properties in a single `theme.css`. This is a direct application of "Simplicity First": a five-widget dashboard does not need a build-time CSS framework, and every config file added is a file the next person has to understand before they can change a colour.

State lives in two React Contexts — `AuthContext` (user, token, role) and `DashboardContext` (selected survey, team, round, charts). No Redux.

### Environment

Use the dedicated conda environment **`hcd`**. Do not install into `base`.

```
conda env create -f environment.yaml
conda activate hcd
```

Verified on the target machine: conda 25.5.1, Python 3.13.5, node v22.19.0, npm 10.9.3, git 2.51.0. The `hcd` environment does not exist yet — creating it is the first task in [EXECUTE.md](./EXECUTE.md).

---

## 6. Users and roles

| Role | Who they are | What they see |
|---|---|---|
| `super_user` | Developers and partners. | Everything a stakeholder sees, plus user management, the pseudonymized response table, schema inspection, and the raw LLM output for prompt debugging. |
| `stakeholder` | The client — the main consumer of the app. | All teams by name, every aggregate widget, the AI prompt, and export. |
| `team_member` | The people filling in the surveys. | Their own team's aggregates and their own personal result. Other teams appear only as anonymized "Team A / B / C" or an organization average. |

### The rule that overrides the usual instinct

**Nobody sees a named individual's responses — not even `super_user`.**

That falls out of locked decision 7. It is worth stating explicitly because the natural thing to build is an admin view that drills down to a person, and here that view must not exist. Individual data is reachable only through `GET /api/metrics/me`, which returns the **caller's own** scores and resolves the identity server-side.

### How the roles are enforced

Two layers, both required:

1. **`require_role(...)`** — a FastAPI dependency on the route. Answers "may you call this at all".
2. **The scope mask** — applied inside the metrics service from the caller's role and `team_id`. Answers "which rows may you see".

The role held in React Context and the token in `localStorage` are **UI convenience only**. Every endpoint re-derives the role from the token on every request. Hiding a nav item is presentation, never a security boundary.

As of Phase 7, `team_member` accounts can also originate from self-signup (`POST /api/auth/signup`), not only the seed generator — signup always assigns `role=team_member`, never `stakeholder`/`super_user`. CSV upload (`POST /api/surveys/{id}/upload`) is likewise no longer `super_user`-exclusive: `team_member` may call it too, scoped to their own team — see locked decision 8.

**As of Phase 8**, signup's `team_id` is optional (decision 14) — a `team_member` may exist with `team_id == ""` until they join or create a team from `/profile`. A team-less `team_member` is blocked server-side (`require_team()`, decision 15) from uploading a CSV or submitting the survey form, and sees empty/zero-`n` results on every team-scoped metrics endpoint rather than another team's data or an error.

---

## 7. The two data sources

Both come from `docs/surveys/SURVEY_EXAMPLE.md`. They are structurally different, which matters more than it first appears:

| | Survey 1 (`s1`) | Survey 2 (`s2`) |
|---|---|---|
| Origin | MSc Data Science group thesis | ProjectHack 27, Rolls Royce Derby |
| Rating model | **Self-report** — you rate yourself | **Peer-rated** — it carries both a `Rater` and a `Person` column |
| DISC | Eight items that pair into D/I/S/C | None derivable |
| Focus | Cognitive load, team gelling, confidence, productivity, working style | Wellbeing, team effectiveness, AI readiness |

The peer-rating structure of survey 2 is easy to miss and expensive to discover late: a naive single-identity row model would average one person's self-view together with five colleagues' views *of* them, with no way to separate them afterwards. The response table therefore carries `subject_id`, `rater_id`, and `rating_type` — see [DATA_MODEL.md](./DATA_MODEL.md).

Neither survey contains a date or round column, so **`round` is assigned at ingest**, not read from the data.

---

## 8. Where to go next

Read [DATA_MODEL.md](./DATA_MODEL.md) — particularly its "Open assumptions" section, which lists the things the source survey does not tell us and which need the project owner's answer before Phase 1. Then work through [EXECUTE.md](./EXECUTE.md) in order.
