# EXECUTE.md — build order

The phase-by-phase task list. **Work through it in order.** Update [STATUS.md](./STATUS.md) as you go.

Read [PLAN.md](./PLAN.md) first. Each phase references the spec document that defines what you are building.

---

## Rules that hold across every phase

1. **Every phase ends with a runnable app.** Never leave the repo in a state where `uvicorn` or `npm run dev` fails.
2. **Phases add; they do not rewrite.** If a later phase forces you to rewrite an earlier one, the order was wrong — record it in [STATUS.md](./STATUS.md).
3. **Commit the synthetic data.** The app must work immediately after a clone, with no generator run and no API key.
4. **Commit `.env.example`; gitignore `.env`.**
5. **Every widget degrades to a placeholder card if its endpoint 404s.** This is what lets a finished frontend coexist with a half-built backend.
6. **Update `environment.yaml` and `requirements.txt` together** whenever a dependency changes — root `CLAUDE.md` requires it.

---

## Blocked on the project owner

One item in [DATA_MODEL.md](./DATA_MODEL.md) § 0 blocks Phase 1:

- [x] **Confirm the option lists for `s2.personal_style` and `s2.preferred_working_culture`.** The source survey gives none. Without them, the survey-2 form offers invented choices and the working-style widget shows meaningless categories. — resolved 2026-08-13 with placeholder options; see STATUS.md.

The other four open assumptions are non-blocking — proceed with the documented defaults and correct them later.

---

## Phase 0 — Skeleton

**Goal:** both halves of the app run and talk to each other.

- [x] Create the conda environment `hcd` (do **not** install into `base`).
- [x] Write `environment.yaml` — python 3.13, fastapi, uvicorn, pandas, numpy, pydantic, python-dotenv, python-multipart, itsdangerous from conda-forge; `openai` under a pip section.
- [x] Write `requirements.txt` mirroring it.
- [x] Write `.env.example` with `NVIDIA_BASE_URL`, `NVIDIA_API_KEY`, `NVIDIA_MODEL`, `HCD_SECRET`.
- [x] Write `.gitignore` — `.env`, `__pycache__/`, `node_modules/`, `dist/`, `*.pyc`.
- [x] `backend/main.py` — FastAPI app, CORS allowing `http://localhost:5173`, and `GET /api/health` returning `{"status": "ok", "ai_configured": false, "surveys": []}`.
- [x] `backend/config.py` — load `.env`, resolve `DATA_DIR`, define `MIN_N = 4`, `MIN_RATERS = 3`, `DISPARITY_THRESHOLD = 20`, `MAX_SERIES = 12`, `CURRENT_ROUND = 1`.
- [x] Scaffold the Vite React app in `frontend/` (plain JavaScript, not TypeScript).
- [x] Install `react-router-dom`, `chart.js`, `react-chartjs-2`.
- [x] Build the layout shell — `MainLayout`, `TopNav`, `LeftSidebar`, `RightSidebar`, and a center placeholder. Static content is fine; the structure is the point.
- [x] `frontend/src/theme.css` — the palette from [FRONTEND_SPEC.md](./FRONTEND_SPEC.md) § 4 as CSS custom properties, light and dark.
- [x] `frontend/src/api/client.js` — a fetch wrapper with the base URL.
- [x] Have the shell call `/api/health` and show the result somewhere visible.
- [x] ~~Remove the stale "selecting genes and ranking" line from the root `CLAUDE.md`~~ — done 2026-08-13, leftover from an unrelated project.

**Acceptance:** `uvicorn backend.main:app --reload` serves `/api/health`; `npm run dev` renders the three-panel shell and displays the health response. Two commands, both green.

---

## Phase 1 — Data spine

**Goal:** real numbers on screen, generated locally, with no auth and no upload.

Spec: [DATA_MODEL.md](./DATA_MODEL.md).

- [x] Write `backend/data/survey_schema.json` for **both** surveys — every item from [DATA_MODEL.md](./DATA_MODEL.md) §§ 2–3, with `key`, `label`, `section`, `type`, `direction`, `concept`, `disc_dimension`. Mark both `scale` blocks `"assumed": true`.
- [x] `backend/data_store.py` — `read_table(name)`, `write_table(name, df)`, `append_rows(name, rows)`. Three functions, not a class.
- [x] **`backend/tools/generate_synthetic_data.py`** — writes `users.csv` and long-format `survey_responses.csv`:
  - 3 teams × 6 members × 3 rounds for `s1`, plus **one deliberately small team of 2** so the k-anonymity guard has something to suppress.
  - Some `s2` peer-rated data — each member rates every other member on their team.
  - Plausible correlations, not uniform noise: high cognitive load should track with low productivity and low confidence, and one team should drift worse across rounds. A dashboard built against random data looks fine and tells you nothing about whether the widgets work.
  - A fixed random seed, so the committed data is reproducible.
- [x] Run it and **commit the generated CSVs**.
- [x] `backend/services/metrics/` — normalization, and `GET /api/metrics/kpis`. Take a `scope` argument from the very first function, even though it is permissive for now.
- [x] Frontend: `KpiCards` widget on the Overview page, reading real values.

**Acceptance:** KPI cards show real numbers with correct deltas; Cognitive Load's delta is coloured by `direction`, not by sign; a card with no previous round shows `—`, not `0`.

**Why the generator comes before upload and before the form:** it unblocks every widget without waiting on real data or on the two blocked answers above.

---

## Phase 2 — The remaining widgets

**Goal:** the full default dashboard, still without auth.

Spec: [FRONTEND_SPEC.md](./FRONTEND_SPEC.md) § 5.

- [x] Metrics service: `GET /api/metrics/disc`, `/evolution`, `/disparity`, `/me` — done 2026-08-13. `/me` needed a temporary identity link since there's no auth yet; see STATUS.md.
- [x] Implement the **k-anonymity guard** (`n < MIN_N` → `{"suppressed": true, ...}`), applied **last**, after all filtering — done 2026-08-13, and retrofitted onto `kpis()` too (Phase 1 had shipped it without the guard; caught and fixed here, see STATUS.md).
- [x] Return `n` on every aggregate and `n_per_round` on evolution — done 2026-08-13.
- [x] `DiscProfile` — radar with **the radial axis explicitly pinned 0–100**, the shares doughnut, the primary-style label, and the mandatory caveat line — done 2026-08-13.
- [x] Survey-gate DISC: `s2` renders ~~the working-style doughnut~~ a placeholder instead — done 2026-08-13. Simplified to a "not collected in this survey" placeholder rather than a full working-style doughnut, since that needs a new endpoint outside this phase's checklist; the gating itself (the acceptance criterion) works. Revisit as a fast-follow.
- [x] `EvolutionTracker` — ordinal round axis, `spanGaps: false`, and **the single-round bar-chart fallback** — done 2026-08-13.
- [x] `DisparityCheck` — horizontal bars, metric dropdown, reference line, **and the spread number plus flag** — done 2026-08-13.
- [x] A temporary ~~role switcher~~ "viewing as" user picker (hardcoded from `users.csv` via a new dev-only `GET /api/dev/users`) — done 2026-08-13. Every synthetic user is currently `role=team_member` (Phase 3 adds real role variety), so this previews *whose* data you see, not yet different *roles*.

**Acceptance:** all five widget slots render for `s1`; switching to `s2` correctly gates DISC; the 2-person team shows the suppression notice rather than numbers; the evolution chart shows the bar fallback when filtered to a single round.

**The one thing that must be right here:** every metrics function takes `scope`. Retrofitting it in Phase 3 means touching every function again.

---

## Phase 3 — Auth and roles

**Goal:** real logins, and the scope mask doing actual work.

Spec: [API_SPEC.md](./API_SPEC.md) §§ 1, 7.

- [x] `users.csv` with `salt` and `password_pbkdf2` columns; update the generator to produce one user per role. — done 2026-08-13. Every synthetic account shares one demo password (`hcd-demo`) so any of them can be used to log in.
- [x] `backend/services/auth/` — `POST /api/auth/login`, `GET /api/auth/me`, tokens via `itsdangerous.URLSafeTimedSerializer`, passwords via `pbkdf2_hmac` with a per-user salt. — done 2026-08-13.
- [x] The `require_role(...)` dependency. — done 2026-08-13. Built as a general, reusable 403 gate; no current route needs to restrict a role yet, so it's proven directly rather than through a live route — see the acceptance note below.
- [x] Build the `Scope` object in the dependency and **wire it into Phase 2's existing `scope` parameters** — no metrics function should need restructuring. — done 2026-08-13. Every `/api/metrics/*` route now depends on `get_scope`; no `MetricsService` method signature changed.
- [x] Implement the scope rules: `team_member` sees own team only; disparity relabels other teams "Team A/B/C". — done 2026-08-13.
- [x] `Login` page, `AuthContext`, token in `localStorage`, session restore on boot, logout. — done 2026-08-13.
- [x] Role-gate the nav items (presentation only). — done 2026-08-13. Team picker and the Admin sidebar item.

**Acceptance:** each of the three roles logs in and sees role-appropriate data and nav; a `team_member` calling `/api/metrics/disparity` gets anonymized team labels; a bad or expired token returns 401; a `team_member` calling `/api/surveys/{id}/upload` gets 403.

Verified 2026-08-13 by curl and in-browser for all three roles, except the last clause: the `upload` route is Phase 4 work and doesn't exist yet, so that specific 403 can't be exercised until then. `require_role` is built and ready for Phase 4's upload route to depend on unchanged — see STATUS.md.

---

## Phase 4 — Survey intake

**Goal:** real data can enter the system.

Spec: [DATA_MODEL.md](./DATA_MODEL.md) § 5, [API_SPEC.md](./API_SPEC.md) § 2.

- [x] `backend/services/surveys/` — `GET /api/surveys`, `GET /{id}/schema` — done 2026-08-13. Also added `GET /{id}/teammates` (not in API_SPEC.md's original list) to support the peer-rated form's "who are you rating" picker — see STATUS.md decisions log.
- [x] `POST /{survey_id}/upload` (`super_user` only), running the full pipeline: save verbatim to `data/raw/` → map columns via the schema → **pseudonymize identities in memory before anything touches disk** → validate against the scale → melt to long → append. Return `{rows_added, rows_rejected, errors}` with row and column named. — done 2026-08-13.
- [x] Admin upload UI: file input, **required round label**, column-mapping preview, result display. — done 2026-08-13. The result display (rows added/rejected, ignored/unmapped columns, the errors table) doubles as the only "preview" this pipeline has — there's no separate pre-commit preview step.
- [x] `POST /{survey_id}/responses` — server derives `subject_id`, `rater_id`, `rating_type`, `team_id`, `round`, `submitted_at`. — done 2026-08-13.
- [x] The React survey form, generated from the schema, branching on `scale.kind` and item `type`. Handle the peer-rated mode for `s2` via `rating_model`. — done 2026-08-13. `react-router-dom` was wired up in this phase to give `Survey`/`Admin` real routes — see STATUS.md decisions log.

**Acceptance:** uploading a CSV with an out-of-range value rejects that row and names the row and column; the raw file appears in `data/raw/`; no real name appears anywhere in `survey_responses.csv`; submitting the form moves the team's KPI value.

**Upload before the form:** it gets real data in sooner, and it is the harder of the two.

---

## Phase 5 — AI

**Goal:** a typed prompt produces a chart that persists.

Spec: [AI_SPEC.md](./AI_SPEC.md). **The sub-order here matters more than anywhere else in this plan.**

### 5a — Prove the render path with no LLM at all

- [ ] The `ChartSpec` pydantic model with the `model_validator` arity rules.
- [ ] `backend/services/charts/` — `POST /api/charts/resolve`, resolving a spec against the long frame. Apply the scope mask **after** validation; treat `spec.filters` as a preference, never a boundary. Handle the empty case with `empty_reason`. Cap series at `MAX_SERIES`.
- [ ] `SpecChart` + `chartRegistry` in the frontend, with all four states (loading, suppressed, empty, error).
- [ ] **Rewrite the five default widgets as checked-in specs rendered through `SpecChart`**, so there is exactly one rendering path.
- [ ] Verify with **handwritten specs** — no model involved.

### 5b — Then add the model

- [ ] `NimClient` — lazy key check, `temperature=0.1`, `response_format={"type":"json_object"}`, 20s timeout. **Importing the AI router must not raise when the key is missing.**
- [ ] Build the system prompt at request time from `survey_schema.json`, including the real team ids and rounds, the arity rules, the worked examples, and **the `{"error": "..."}` escape hatch**.
- [ ] `POST /api/ai/customize` — parse, validate, check metric keys against the schema, **retry exactly once** with the error and `difflib` close matches, then fail cleanly.
- [ ] Log raw responses to `backend/data/ai_debug.log`; expose via `GET /api/ai/debug` for `super_user`.

### 5c — Then persist

- [ ] `charts.csv` with `page` and `position`; `GET`/`POST`/`DELETE /api/charts`.
- [ ] The right sidebar: textarea with the 500-char cap, Generate, preview, Add to dashboard / Discard, error handling that **keeps the prompt text**.
- [ ] The My Charts page.

### 5d — Then insights

- [ ] The aggregate digest builder (post-suppression only).
- [ ] `GET /api/ai/insights` + `POST /api/ai/insights/refresh`, cached in `ai_insights_cache.json`.
- [ ] The `AiInsights` card.

**Acceptance:** a handwritten spec renders before any model call exists; "compare cognitive load across teams" produces a valid chart; a nonsense prompt fails gracefully with the text preserved; a prompt naming a metric that does not exist gets corrected by the retry or fails cleanly; with `NVIDIA_API_KEY` unset the app still starts and the whole dashboard works.

**Why 5a comes first:** introducing the model before the render path is proven means debugging two unknowns at once. When nothing appears on screen you cannot tell whether the model produced a bad spec or the renderer cannot draw a good one. Get 5a working with a spec you typed yourself, and every later failure has exactly one possible cause. This is the sequencing mistake most likely to cost days.

---

## Phase 6 — Polish

- [ ] Loading skeletons on every widget.
- [ ] Error toasts for failed mutations.
- [ ] `n` visible on every aggregate and every tooltip.
- [ ] The scale-assumption footnote, wherever numbers are shown.
- [ ] The DISC caveat line (if not already in place from Phase 2).
- [ ] The differencing-across-rounds limitation noted in the UI.
- [ ] Sidebar collapse; the sub-1200px slide-over for the right sidebar.
- [ ] Dark mode verified against the dark palette values.
- [ ] Open the app and look at every widget for label collisions and overflow — the palette is validated, the layout is not.

---

## End-to-end verification

Run this whole sequence on a fresh clone before calling the build done:

1. `conda env create -f environment.yaml && conda activate hcd`
2. `uvicorn backend.main:app --reload` → `/api/health` returns ok.
3. `cd frontend && npm install && npm run dev` → the shell loads.
4. Log in as a `team_member`. The Overview page shows all five widgets with committed synthetic data. Other teams are anonymized in the disparity widget.
5. Log in as a `stakeholder`. Team names are real; the team picker works.
6. Log in as a `super_user`. Upload a CSV with one deliberately out-of-range value → that row is rejected, named by row and column; the raw file lands in `data/raw/`.
7. `grep` `survey_responses.csv` for any real name from the upload → **no matches.**
8. Filter to the 2-person team → the suppression notice appears instead of numbers.
9. Filter to a single round → the evolution widget shows the bar fallback, not a blank chart.
10. Type "compare cognitive load across teams" in the sidebar → a chart appears. Add it, reload the page, confirm it is still there.
11. Unset `NVIDIA_API_KEY` and restart → the app starts, the dashboard works, the AI panels say "not configured".
