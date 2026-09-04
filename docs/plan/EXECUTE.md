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

Spec: [API_SPEC.md](./API_SPEC.md) §§ 1, 8.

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

Verified 2026-08-13 by curl and in-browser: a hand-built `s1` CSV with one out-of-range cell and one unmapped column, uploaded as `super_user`, named the exact row/column in `errors` while the other valid cells from that same row still landed in `survey_responses.csv`; the raw file appeared byte-identical in `data/raw/`; a grep for the test file's identity values against `survey_responses.csv` found no matches. A `team_member` submitted the `s1` self-report form and `s1.overall_productivity` moved from 45.8 to 53.6 (n 6→7); a second `team_member` submitted the peer-rated `s2` form against a teammate picked from the new `/teammates` roster, producing distinct `subject_id`/`rater_id` and `rating_type=peer`. A `team_member` calling `/api/surveys/s1/upload` got 403 — this also closes out Phase 3's acceptance line above, which could not be exercised until this route existed. All test data was wiped by re-running `generate_synthetic_data.py` afterward, so the committed dataset is unchanged from its fixed-seed baseline. See STATUS.md's decisions log for the encoding bug caught during this verification and the one known gap left open (`GET /api/metrics/me` doesn't yet see live-submitted responses).

**Upload before the form:** it gets real data in sooner, and it is the harder of the two.

---

## Phase 5 — AI

**Goal:** a typed prompt produces a chart that persists.

Spec: [AI_SPEC.md](./AI_SPEC.md). **The sub-order here matters more than anywhere else in this plan.**

### 5a — Prove the render path with no LLM at all

- [x] The `ChartSpec` pydantic model with the `model_validator` arity rules — done 2026-08-14. `backend/chart_spec.py`, root-level like `scope.py`/`pseudonym.py` since it's shared by `charts/` and `ai/`.
- [x] `backend/services/charts/` — `POST /api/charts/resolve`, resolving a spec against the long frame. Apply the scope mask **after** validation; treat `spec.filters` as a preference, never a boundary. Handle the empty case with `empty_reason`. Cap series at `MAX_SERIES` — done 2026-08-14.
- [x] `SpecChart` + `chartRegistry` in the frontend, with all four states (loading, suppressed, empty, error) — done 2026-08-14.
- [x] ~~Rewrite the five default widgets as checked-in specs rendered through `SpecChart`, so there is exactly one rendering path~~ — done 2026-08-14 for four of the five: KPI cards (five `type: "kpi"` specs), Evolution, and Disparity now render through `SpecChart`. **DISC profile is the deliberate exception** — kept on its existing `GET /api/metrics/disc`/`/me` endpoints; see STATUS.md's decisions log for why.
- [x] Verify with **handwritten specs** — no model involved — done 2026-08-14, both via curl and in-browser for all three roles.

### 5b — Then add the model

- [x] `NimClient` — lazy key check, `temperature=0.1`, `response_format={"type":"json_object"}`, 20s timeout. **Importing the AI router must not raise when the key is missing** — done 2026-08-14, verified by starting the app with `NVIDIA_API_KEY` unset.
- [x] Build the system prompt at request time from `survey_schema.json`, including the real team ids and rounds, the arity rules, the worked examples, and **the `{"error": "..."}` escape hatch** — done 2026-08-14. The spec's enum lists (`type`/`group_by`/`aggregate`) are derived from `ChartSpec` via `typing.get_args` rather than hand-copied, so the prompt can't drift from the model.
- [x] `POST /api/ai/customize` — parse, validate, check metric keys against the schema, **retry exactly once** with the error and `difflib` close matches, then fail cleanly — done 2026-08-14, verified live against the real NVIDIA NIM model.
- [x] Log raw responses to `backend/data/ai_debug.log`; expose via `GET /api/ai/debug` for `super_user` — done 2026-08-14.

### 5c — Then persist

- [x] `charts.csv` with `page` and `position`; `GET`/`POST`/`DELETE /api/charts` — done 2026-08-14.
- [x] The right sidebar: textarea with the 500-char cap, Generate, preview, Add to dashboard / Discard, error handling that **keeps the prompt text** — done 2026-08-14.
- [x] The My Charts page — done 2026-08-14. Real `/my-charts` route; "Overview" also became a real `NavLink` (to `/`) so there's a way back.

### 5d — Then insights

- [x] The aggregate digest builder (post-suppression only) — done 2026-08-14. Calls `MetricsService.kpis()`/`.disparity()` directly rather than duplicating their logic, so the digest can never describe a number that bypassed k-anonymity.
- [x] `GET /api/ai/insights` + `POST /api/ai/insights/refresh`, cached in `ai_insights_cache.json` — done 2026-08-14.
- [x] The `AiInsights` card — done 2026-08-14, replacing `AiInsightsPlaceholder` (removed).

**Acceptance:** a handwritten spec renders before any model call exists; "compare cognitive load across teams" produces a valid chart; a nonsense prompt fails gracefully with the text preserved; a prompt naming a metric that does not exist gets corrected by the retry or fails cleanly; with `NVIDIA_API_KEY` unset the app still starts and the whole dashboard works.

Verified 2026-08-14, live against the real NVIDIA NIM model (not just handwritten specs) for every clause: 5a's five handwritten specs plus a deliberate arity violation (422) and an out-of-range-round filter (empty ≠ suppressed) all resolved correctly via curl, then the migrated KpiCards/EvolutionTracker/DisparityCheck widgets were confirmed in-browser for `stakeholder`, `team_member`, and the suppressed 2-person `team-d`. "compare cognitive load across teams" and two other real prompts each produced a valid, correctly-scoped chart; a nonsense prompt and an out-of-domain prompt both got the model's `{"error": ...}` escape hatch cleanly, with the prompt text preserved in the textarea. `ai_debug.log` recorded both attempts of a forced retry case. Unset `NVIDIA_API_KEY` and restarted: app still started, `/api/health` reported `ai_configured: false`, `/api/ai/customize` and `/api/ai/insights` both returned the not-configured message with HTTP 200, and the rest of the dashboard (KPIs, DISC, Evolution, Disparity) kept working. A chart added via the sidebar survived a full page reload (closes end-to-end step 10 below). See STATUS.md's decisions log for four deliberate deviations from a literal reading of this checklist.

**Why 5a comes first:** introducing the model before the render path is proven means debugging two unknowns at once. When nothing appears on screen you cannot tell whether the model produced a bad spec or the renderer cannot draw a good one. Get 5a working with a spec you typed yourself, and every later failure has exactly one possible cause. This is the sequencing mistake most likely to cost days.

---

## Phase 6 — Polish

- [x] Loading skeletons on every widget — done 2026-08-14. `KpiCards`/`EvolutionTracker`/`DisparityCheck`'s chart body already had this via `SpecChart`; `DiscProfile` and `AiInsights` were still using a plain "Loading…" `PlaceholderCard` and were switched to `SkeletonCard`.
- [x] Error toasts for failed mutations — done 2026-08-14. New `ToastContext`/`ToastStack` (top-right, auto-dismiss, click-to-dismiss). Wired into the two mutations that previously had **no** error handling at all (`RightSidebar`'s "Add to dashboard", `MyCharts`'s delete button) and into `AiInsights`'s Refresh, whose failure used to blank out already-loaded good bullets — it now toasts and leaves the card alone. `Survey`/`Admin`/the AI-generate panel keep their existing spec-mandated inline errors.
- [x] `n` visible on every aggregate and every tooltip — done 2026-08-14. Already true everywhere via `optionsFor.js` except `DiscProfile`'s Radar/Doughnut, which build their own Chart.js options outside that shared path (a deliberate exception, see STATUS.md) and had no tooltip callback at all; both now show `(n = ...)`.
- [x] The scale-assumption footnote, wherever numbers are shown — done 2026-08-14. Previously only shown on the `Survey` form. `DashboardContext` now fetches the current survey's schema and exposes `scaleAssumed`; `KpiCards`, `DiscProfile`, `EvolutionTracker`, and `DisparityCheck` each render the footnote when it's true (both `s1`/`s2` today, since both are still `"assumed": true`).
- [x] The DISC caveat line (if not already in place from Phase 2) — already in place since Phase 2 (`disc.caveat`, `DiscProfile.jsx`). Nothing to build.
- [x] The differencing-across-rounds limitation noted in the UI — done 2026-08-14. One-sentence footnote added to `EvolutionTracker` and `KpiCards` (the two widgets that show `delta_vs_previous_round`/round comparisons); `n` visibility itself already existed.
- [x] Sidebar collapse; the sub-1200px slide-over for the right sidebar — done 2026-08-14. Left sidebar collapses to an icon rail (emoji glyph per nav item, `title` tooltip, state in `MainLayout`). Right sidebar becomes a fixed slide-over with a floating toggle and backdrop below 1200px via a new `theme.css` media query; unchanged as a static column above it.
- [x] Dark mode verified against the dark palette values — done 2026-08-14, in-browser (the session's OS/Chrome theme is dark, so this was the default render, not an emulated one). Every widget, the collapsed left sidebar, and the DISC tooltip all matched the documented dark tokens; no hardcoded colors found.
- [x] Open the app and look at every widget for label collisions and overflow — done 2026-08-14. No new overflow found; the existing `min-width: 0` pattern on `.overview-grid > div`/`.chart-container` was left untouched and continued to hold up under the new footnotes and the collapsed-sidebar reflow.

**Bundled in, not on the original checklist:** `DisparityCheck`'s metric dropdown used to call `GET /api/metrics/kpis` (scope-filtered) to populate itself, which meant a `team_member` on a suppressed team never got a successful response and the dropdown was stuck on "Loading…" forever — a real bug flagged in STATUS.md's Phase 5a decisions log as reasonable to fix alongside this phase. It now derives its options from the same schema fetch the scale-assumption footnote needed anyway, which has no scope at all, so it can't break this way again. Verified live logged in as a `team-d` (2-person, suppressed) `team_member`: the dropdown populates and the chart renders normally.

**Acceptance:** every widget shows a shimmer skeleton while loading, never bare "Loading…" text; DISC's tooltips show `n` alongside every other chart's; the scale-assumption and differencing-across-rounds footnotes appear on every numeric widget; a failed chart save, chart delete, or insights refresh surfaces a dismissible toast without losing the user's in-progress state (prompt text, existing insights); the left sidebar collapses to an icon rail and the right sidebar becomes a slide-over below 1200px; dark mode matches FRONTEND_SPEC.md §4 with no hardcoded colors.

Verified 2026-08-14, in-browser via the Chrome browser tools, logged in as both a normal (`team-a`) and a suppressed (`team-d`) `team_member`: skeletons render on first load for `DiscProfile`/`AiInsights`/`DisparityCheck`; hovering a DISC radar/doughnut point shows `D: 30.4 (n = 6)`; KPI cards and Evolution show both new footnotes, DISC and Disparity show the scale-assumption footnote; collapsing the left sidebar reflows the KPI row from 2 to 4 columns and keeps icons + hover tooltips; a simulated `POST /api/charts` failure (fetch patched in-page for the test) produced the toast "Could not save chart: Simulated network failure" while leaving the prompt and chart preview in place, and nothing was persisted (confirmed empty on My Charts). `npm run lint` (oxlint) and `npm run build` both stayed clean. The sub-1200px right-sidebar breakpoint was confirmed via `window.matchMedia('(max-width: 1200px)').matches` and the toggle button's computed `display` flipping to `flex` under a narrow viewport — the sandbox's window-resize automation proved unreliable for a full visual screenshot at that width, so that specific breakpoint is programmatically, not visually, verified; the CSS itself mirrors the already-working left-sidebar/backdrop pattern.

---

## Phase 7 — Customizable dashboard, self-serve upload, sign-up, and the remaining nav pages

**Goal:** four project-owner-requested features land on top of the completed Phase 0–6 build: a reorderable/renameable Dashboard, a wider CSV-upload permission, sign-up, and real Team Health / Working Style / Comparison pages.

Spec: [PLAN.md](./PLAN.md) § 3 decisions 8–12, [API_SPEC.md](./API_SPEC.md) §§ 1, 2, 5, [FRONTEND_SPEC.md](./FRONTEND_SPEC.md) §§ 1, 2, [DATA_MODEL.md](./DATA_MODEL.md) §§ 5, 7.

- [x] Backend: `POST /api/auth/signup` — creates a `team_member` account (name, email, password, team_id), rejects a duplicate email, returns `{token, user}` like login so the frontend can auto-log-in. — done 2026-08-18.
- [x] Backend: widen `POST /api/surveys/{id}/upload`'s role gate from `super_user`-only to `team_member`+`super_user`; for a `team_member` caller, force every row's `team_id` to `scope.team_id`, ignoring the CSV's own team meta column. — done 2026-08-18.
- [x] Backend: `PATCH /api/charts/reorder` — body `{survey_id, page, chart_ids}` (the full ordered list), rewrites `position` for every matching row; 400 if the given id set doesn't match the caller's existing charts for that page. — done 2026-08-18.
- [x] Backend/data: one-time migration of existing `charts.csv` rows from `page="my-charts"` to `page="dashboard"`. — done 2026-08-18, via new `backend/tools/migrate_charts_page.py`.
- [x] Frontend: rename My Charts → Dashboard — route, nav label, and stored `page` key all become `dashboard`; add drag-and-drop reorder (new dependency, e.g. `@dnd-kit/core`+`@dnd-kit/sortable`) calling the new reorder endpoint; keep the existing per-chart delete button working unchanged. — done 2026-08-18. `pages/MyCharts.jsx` replaced by `pages/Dashboard.jsx`.
- [x] Frontend: `Signup.jsx` (name, email, password, team picker — reusing `DashboardContext`'s hardcoded team list), a login/signup toggle in the logged-out view (mirroring `Login.jsx`'s style), and `AuthContext.signup()`. — done 2026-08-18. The team list is a second hardcoded copy in `Signup.jsx`, not imported from `DashboardContext` — that context only wraps the logged-in tree, and `Signup` renders in the logged-out branch of `App.jsx`, outside it.
- [x] Frontend: open the CSV upload page to `team_member` — remove the client-side `super_user`-only redirect gate (the backend re-checks the role regardless). — done 2026-08-18. Two independent gates existed (`App.jsx`'s route ternary and `LeftSidebar.jsx`'s nav-item conditional); both were widened.
- [x] Frontend: `TeamHealth.jsx` (`KpiCards`+`EvolutionTracker`, larger), `WorkingStyle.jsx` (`DiscProfile`, larger), `Comparison.jsx` (`DisparityCheck`, larger) — new routes `/team-health`, `/working-style`, `/comparison`, and real `NavLink`s in `LeftSidebar.jsx` replacing the three static `<li>`s. — done 2026-08-18. No widget prop changes — all four reused widgets already read every filter from `DashboardContext` and size purely via CSS, so each new page is just the widget(s) mounted inside a larger-`.chart-container` wrapper class.

**Acceptance:** a new user can sign up, picks a team, and lands in the app already logged in; a `team_member` can upload a CSV and every resulting row carries their own `team_id` regardless of what the CSV's team column said; dragging a chart to a new position in Dashboard persists across a reload; deleting a chart still works; Team Health, Working Style, and Comparison are each reachable from the sidebar and render the expected widget(s) larger; a `stakeholder` calling the upload endpoint still gets 403.

Verified 2026-08-18, backend end-to-end via curl (a fresh backend restart was required first — the running `uvicorn` process predated this session's code and was serving stale routes): signup returned a 201 `{token, user}` with `role: "team_member"`; a repeat signup with the same email, and with a case-varied duplicate (`Priya@x.com` vs `priya@x.com`), both got 409; an unknown `team_id` got 422; the new account then logged in successfully. **The specific test this phase's scoping session flagged in `STATUS.md`**: uploaded a hand-built `s1` CSV whose `group number` meta column named `team-b` to every row, once as a `team-a` `team_member` and once as `super_user` — the `team_member`'s upload landed every row under `team-a` (the override winning), the `super_user`'s upload under `team-b` (the CSV's column winning), proving the override is role-conditional, not universal. A `stakeholder` token still got 403 on upload. `PATCH /api/charts/reorder` correctly reordered two scratch charts (confirmed via a follow-up `GET`) and correctly 400'd when given an incomplete id set. `python -m backend.tools.migrate_charts_page` migrated exactly the one pre-existing `page="my-charts"` row to `"dashboard"` (confirmed via `GET /api/charts?...&page=dashboard`) and was a confirmed no-op on a second run. All test data (charts, survey_responses rows, the signup account, the raw uploaded file) was wiped afterward, so the committed dataset is unchanged from its fixed-seed baseline.

On the frontend: `npm run build` and `npm run lint` both stayed clean (only the pre-existing `only-export-components` oxlint warning pattern, unchanged in count). The Vite dev server was confirmed serving the new/changed modules (`Signup.jsx`, `Dashboard.jsx` with `@dnd-kit` resolving, `TeamHealth.jsx`, `WorkingStyle.jsx`, `Comparison.jsx`, `LeftSidebar.jsx`, `App.jsx`) with no transform errors. **One verification gap, not silently skipped**: this session had no working browser-automation connection (the Chrome extension reported not connected), so the UI itself was not click-tested — no confirmed screenshot of the login/signup toggle, the drag-and-drop reorder gesture, or the three new pages actually rendering in a real browser. Everything checkable without a browser (backend behavior via curl, build, lint, module resolution) passed. A follow-up session with working browser tooling should do the visual pass EXECUTE.md's other phases have all had: log in as each role, click through all three new nav pages, drag-reorder a chart on `/dashboard` and confirm it survives a reload, and complete the sign-up flow end to end.

---

## Phase 8 — Dynamic teams, optional team-at-signup, standalone upload pipeline

**Goal:** teams become a real, user-creatable entity instead of a hardcoded 4-value list; a user can sign up without a team and pick or create one afterward from a new Profile page; a `team_member` is blocked, server-side, from uploading a CSV or submitting the survey form until they have a team; and two real, previously-latent scope bugs that only become reachable once a team-less `team_member` can exist are fixed.

Spec: [PLAN.md](./PLAN.md) § 3 decisions 13–17, [DATA_MODEL.md](./DATA_MODEL.md)'s `teams.csv` section (§ 7) and its Phase 8 fix note (§ 6), [API_SPEC.md](./API_SPEC.md) §§ 1, 2, 3, [FRONTEND_SPEC.md](./FRONTEND_SPEC.md) §§ 1, 2, 6.2–6.4.

- [x] Backend/data: `backend/data/teams.csv` (`team_id, name, created_by, created_at`), read/written via the existing `data_store.py` `read_table`/`write_table`/`append_rows` — no new abstraction. — done 2026-08-19.
- [x] Backend: new `backend/services/teams/` (`service.py` + `routes.py`, mounted in `main.py` alongside the other five service routers) — `GET /api/teams` (any role, includes `member_count`), `POST /api/teams` (any role, body `{name}`, 409 on a case-insensitive duplicate, `team_id = str(uuid4())`). — done 2026-08-19.
- [x] Backend: `PATCH /api/auth/me/team` in `services/auth/` (`require_role("team_member")`, body `{team_id}` validated against `teams.csv` — 404 if unknown — updates the caller's own `users.csv` row, returns the updated `user` object). — done 2026-08-19.
- [x] Backend: `POST /api/auth/signup`'s `team_id` becomes `str | None = None`. `AuthService.signup()` drops the hardcoded `VALID_TEAM_IDS` set for a `teams.csv` existence check (422 if the given id is unknown); an omitted `team_id` is written as `""`. — done 2026-08-19.
- [x] Backend: new `require_team()` dependency in `services/auth/dependencies.py` (403 if `role == "team_member"` and `team_id` is empty), applied to `POST /surveys/{id}/upload` and `POST /surveys/{id}/responses`. — done 2026-08-19.
- [x] Backend fix: `MetricsService.kpis()`/`disc()`/`evolution()`'s `if effective_team_id:` falsy-skip pattern (lines ~46-48, ~121-123, ~229-231 as of this writing) silently drops the team filter for a team-less `team_member`, exposing every team's data. Filter unconditionally to `scope.team_id` whenever `not scope.can_see_all_teams`, so an empty `team_id` correctly matches zero rows instead of matching everything. — done 2026-08-19. `_delta()` had the identical pattern one level deeper (not named in this checklist line) and got the same fix — see STATUS.md's decisions log.
- [x] Backend fix: `MetricsService._team_label()` and `ChartsService._anonymize_team_labels()` stop deriving a display name from `team_id.split("-")[-1]` (only ever safe for the four legacy `team-<letter>` ids) and resolve it via `read_table("teams")` instead. — done 2026-08-19.
- [x] Backend/data: `backend/tools/migrate_seed_teams.py` (new, mirrors `migrate_charts_page.py`'s shape) — seeds `teams.csv` with the four legacy teams (`team-a`..`team-d` → `"Team A"`.."Team D"`) if not already present; idempotent. **Run before or alongside this phase's code ships** — the label-resolution fix above depends on `teams.csv` existing for every currently-displayed team. — done 2026-08-19, run once against the committed dataset; `teams.csv` is now committed.
- [x] Backend/data: `backend/tools/generate_synthetic_data.py` gains a `make_teams()` writing the same four rows, so a from-scratch regenerate (not just the committed CSVs) produces a self-consistent `teams.csv` too. — done 2026-08-19.
- [x] Frontend: `Signup.jsx` — remove the team `<select>` and its `TEAMS` const; `AuthContext.signup()` / `api/client.js#signup()` drop the `teamId` parameter. — done 2026-08-19.
- [x] Frontend: new `pages/Profile.jsx` + a real `/profile` route in `App.jsx` + a working "Profile" link in `TopNav.jsx` (all three named in `FRONTEND_SPEC.md` since before Phase 7, none built until now) — identity display, plus for a team-less `team_member` a join picker (`GET /api/teams` + `PATCH /api/auth/me/team`) and a create-team mini-form (`POST /api/teams` then `PATCH /api/auth/me/team`); for a team-having `team_member`, a "switch team" affordance reusing the same picker. — done 2026-08-19. Reused `admin-page`/`admin-form` CSS classes rather than inventing page-specific styling — see STATUS.md decisions log.
- [x] Frontend: `Admin.jsx` and `Survey.jsx` — for a team-less `team_member`, replace the form with a "you need a team" notice (reusing the existing lock-icon `NoticeCard` pattern) linking to `/profile`, instead of surfacing a raw 403. — done 2026-08-19.
- [x] Frontend: `DashboardContext.jsx` drops its hardcoded `TEAMS` const, fetches `GET /api/teams` once, and exposes `teams` as `{team_id, name, ...}[]`; `TopNav.jsx`'s two `t.label` reads become `t.name`, and its own-team fallback handles an empty `user.team_id` ("No team yet"). — done 2026-08-19. `DashboardContext` also gained a `refreshTeams()` so Profile's create-team flow can update the picker's option list immediately, without a full reload — not explicitly in this checklist line, see STATUS.md decisions log.

**Acceptance:** a brand-new signup lands logged in with no team and sees the "you need a team" notice on Admin and Survey; from `/profile`, they create a new team and are immediately assigned to it; uploading a CSV as that lone member with ≥`MIN_N` (4) distinct respondents makes KPIs, DISC, evolution, disparity, and AI insights all return real, non-suppressed numbers for that team — with the correct human-readable team name shown to a `stakeholder`/`super_user` on disparity and on a team-grouped chart, not a garbled uuid — even though `users.csv` still has exactly one row for that team; a second, still team-less `team_member` sees empty/zero-`n` results (never another team's data) on every team-scoped metrics endpoint and gets 403 on both upload and survey-submit; `python -m backend.tools.migrate_seed_teams` run against the committed dataset leaves every existing widget's team labels unchanged.

Verified 2026-08-19, backend via curl and frontend in-browser (Chrome tools):

Backend — `migrate_seed_teams.py` seeded the four legacy teams and was confirmed idempotent on a second run; `GET /api/teams` listed them with correct `member_count`; `POST /api/teams` created a team and 409'd on a case-insensitive duplicate name. Signup with no `team_id` returned 201 with `team_id: ""`; signup with an unknown `team_id` returned 422. `PATCH /api/auth/me/team` returned 404 for an unknown team, 200 with the updated user for a valid one, and 403 for `stakeholder`. As a team-less `team_member`: `GET /api/metrics/kpis` returned all-null/`n:0` (not a leak — this is what closes decision 13/§6's falsy-skip fix); `POST /upload` and `POST /responses` both 403'd via the new `require_team()` gate. That user then joined a newly created team, uploaded a 4-respondent CSV, and got back non-suppressed KPIs (`n: 4`); a `stakeholder`'s disparity view showed the new team under its real name ("Solo Squad" in the test), not a garbled uuid split — confirming the `_team_label()`/`_anonymize_team_labels()` fix. A second, separately-signed-up team-less user confirmed empty/zero-`n` results, never the first user's data, on both `/metrics/kpis` and `/charts/resolve`. All test signups, the test team, the uploaded CSV, and its raw file were wiped by regenerating synthetic data (which now also seeds `teams.csv` via the new `make_teams()`) and restoring the committed `users.csv`/`survey_responses.csv` — only `teams.csv` is a genuinely new committed file.

Frontend — signed up a new user with no team in a real browser: TopNav showed "No team yet"; `/admin` and `/survey/s1` both rendered the lock-icon "you need a team" notice with a working "Go to Profile" link; `/profile` showed identity (name/email/role) plus the join-or-create flow; created a team from there, and TopNav updated to the new team's name immediately with no page reload; `/admin` then rendered the real upload form instead of the notice. `npm run build` and `npm run lint` both stayed clean (lint: only the pre-existing `only-export-components` warning pattern, unchanged in count).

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
