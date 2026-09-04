# FRONTEND_SPEC.md — layout, rendering, and the default widgets

The React app: how it is laid out, how state moves, how every chart gets drawn through a single path, and exactly what each default widget shows.

Read [PLAN.md](./PLAN.md) for context, [API_SPEC.md](./API_SPEC.md) for the endpoints, and [DATA_MODEL.md](./DATA_MODEL.md) for what the numbers mean.

---

## 1. Layout

```
┌────────────────────────────────────────────────────────────────────┐
│ TopNav                                                             │
│ HCD · [survey ▾] · [round ▾] · [team ▾] ·        · Profile · Logout│
├──────────┬──────────────────────────────────┬──────────────────────┤
│ Left     │  Dashboard                       │ Right Sidebar        │
│ Sidebar  │  ┌────────────┬────────────┐     │                      │
│          │  │ KPI cards            │       │  Ask for a chart     │
│ Overview │  ├────────────┼────────────┤     │  ┌────────────────┐  │
│ Team     │  │ DISC       │ Evolution  │     │  │ textarea       │  │
│  Health  │  ├────────────┴────────────┤     │  └────────────────┘  │
│ Working  │  │ Disparity check         │     │      [ Generate ]    │
│  Style   │  ├─────────────────────────┤     │                      │
│ Compar-  │  │ AI insights             │     │  ── preview ──       │
│  ison    │  └─────────────────────────┘     │  [Add] [Discard]     │
│ Dashboard│                                  │                      │
│ ─────────│                                  │                      │
│ Survey   │                                  │                      │
│ Admin    │                                  │                      │
└──────────┴──────────────────────────────────┴──────────────────────┘
```

Both sidebars collapse to an icon rail. On screens under 1200px the right sidebar becomes a slide-over panel rather than a column.

### TopNav

| Control | Notes |
|---|---|
| Survey picker | `s1` / `s2`, from `GET /api/surveys`. Changing it reloads every widget — the two surveys share no metric keys. |
| Round picker | Populated from the selected survey's `rounds`. "Latest" is the default. |
| Team picker | Only shown to `stakeholder` and `super_user`. A `team_member` sees a static label with their own team's name — or, as of Phase 8, "No team yet" if they haven't joined one. |
| Profile / Logout | Right-aligned. **Profile becomes a working link to `/profile` in Phase 8** — it was named here since before Phase 7 but the page itself was never built until now. |

### LeftSidebar

Dashboard pages, all built into the frontend — there is no persistence for pages in v0 (see [DATA_MODEL.md](./DATA_MODEL.md) § 7):

| Page | Contains |
|---|---|
| Overview | All five default widgets — this is *the* default dashboard |
| Team Health | KPI cards + evolution tracker, larger |
| Working Style | DISC profile, larger, plus per-dimension detail |
| Comparison | Disparity check, larger, with the metric dropdown |
| Dashboard | Saved AI-generated charts — reorderable by drag-and-drop, deletable. Renamed from "My Charts" in Phase 7; its route (`/dashboard`) and stored `charts.csv` `page` value (`"dashboard"`) both changed with it. |

Team Health, Working Style, and Comparison are real `NavLink`s as of Phase 7 (each mounting the existing widget(s) named above, at a larger size, via a dedicated page component) — before Phase 7 they were static, non-clickable `<li>` text with no route behind them.

Below a divider: **Survey** (all roles) and **Admin** (`team_member` and `super_user` — see § 6.2).

### RightSidebar — the AI prompt

1. A textarea, capped at **500 characters** with a live counter. The cap is enforced here and again on the server.
2. A **Generate** button, disabled while a request is in flight.
3. A spinner during the call (the backend timeout is 20s, so this can be a noticeable wait — say "Thinking…" rather than showing a bare spinner).
4. The result:
   - **Success** — a `SpecChart` preview plus **Add to dashboard** and **Discard**.
   - **Failure** — the error message, with **the prompt text left in the textarea** so the user edits rather than retypes.
   - **Not configured** — "AI is not configured" and a disabled input.
5. The last few prompts of the session, clickable to re-fill the textarea.

---

## 2. Routing and state

### Routes

| Path | Page | Guard |
|---|---|---|
| `/login` | Login | Public. Not actually a routed path — logged-out visitors always see `Login`, state-toggled (see below) to `Signup`, regardless of URL. |
| `/` | Overview | Authenticated |
| `/team-health` | Team Health (Phase 7) | Authenticated |
| `/working-style` | Working Style (Phase 7) | Authenticated |
| `/comparison` | Comparison (Phase 7) | Authenticated |
| `/dashboard` | Dashboard — renamed from `/my-charts` in Phase 7 | Authenticated |
| `/survey/:surveyId` | Survey form | Authenticated. Blocked with a "you need a team" notice for a team-less `team_member` (Phase 8). |
| `/profile` | Profile — **built in Phase 8** (named in this table since before Phase 7, but the page didn't exist until now) | Authenticated |
| `/admin` | Admin (CSV upload; users, AI debug for `super_user`) | `team_member` and `super_user` as of Phase 7 (was `super_user`-only). Blocked with a "you need a team" notice for a team-less `team_member` (Phase 8). |

Sign-up is reached the same way Login already is — toggled in the logged-out view, not a routed `/signup` path. A "Create an account" link on `Login` switches to `Signup`; "Already have an account? Log in" switches back.

### Two contexts, no Redux

**`AuthContext`** — `{ user, token, role, login(), signup(), logout() }`. `signup(name, email, password)` (Phase 8: dropped the `teamId` parameter — see § 6.3) calls `POST /api/auth/signup` and, on success, logs the new user in exactly like `login()` does — same token-in-`localStorage` path.

**`DashboardContext`** — `{ surveyId, teamId, round, page, charts, teams, addChart(), removeChart(), reorderCharts() }`. Every widget reads its filters from here, so changing the survey picker updates all of them at once. `reorderCharts(chartIds)` (Phase 7) calls `PATCH /api/charts/reorder` after a drag-and-drop and optimistically re-sorts local `charts` state.

**Phase 8: `teams` replaces a hardcoded constant.** Before Phase 8, the team picker's options were a hardcoded `TEAMS` array (duplicated a second time in `Signup.jsx`). `DashboardContext` now fetches `GET /api/teams` once (the same pattern as its existing schema-fetch effect) and exposes the result as `teams`, shaped `{team_id, name, ...}[]`. `TopNav.jsx`'s two lookups against the old array's `label` field become `name` lookups instead — there is no compatibility shim mapping one field name to the other, since both call sites are trivial to update directly.

### The role in Context is not a security boundary

`AuthContext.role` decides which nav items render. That is **presentation only**. Every endpoint re-derives the role from the bearer token on every request, and the scope mask is applied server-side. Never write a component that assumes hiding a button is sufficient.

---

## 3. `SpecChart` — the single rendering path

**Every chart in the app — the five default widgets and every AI-generated chart alike — is a `SpecChart` over a `ChartSpec`.** The default widgets are simply specs checked into the codebase instead of produced by a model.

This is worth stating plainly because the tempting alternative is to hand-write five bespoke widget components and add the AI path separately. That gives two rendering paths, two sets of empty-state handling, and two places every future fix has to land. One path is the whole point.

```jsx
function SpecChart({ spec }) {
  // Fetches the data for a spec and draws it. Every chart in the app comes through
  // here, so empty states, suppression notices, and error handling are written once.
  const { data, error, loading } = useResolve(spec)

  if (loading)               return <SkeletonCard title={spec.title} />
  if (error)                 return <PlaceholderCard title={spec.title} message="Could not load this chart" />
  if (data.meta.suppressed)  return <NoticeCard title={spec.title} message={data.meta.reason} icon="lock" />
  if (data.meta.empty_reason) return <NoticeCard title={spec.title} message={data.meta.empty_reason} />

  const Chart = chartRegistry[spec.type]
  return (
    <ErrorBoundary fallback={<PlaceholderCard title={spec.title} />}>
      <Chart data={data} options={optionsFor(spec, data)} />
      {data.meta.truncated && <Footnote>Showing the first 12 series.</Footnote>}
      <Footnote>n = {data.meta.n}</Footnote>
    </ErrorBoundary>
  )
}
```

`chartRegistry.js` is a plain map:

```js
export const chartRegistry = {
  bar: Bar, line: Line, radar: Radar, doughnut: Doughnut, kpi: KpiCard,
}
```

### Four states every chart must handle

| State | Rendered as | Why it matters |
|---|---|---|
| Loading | Skeleton card | — |
| Suppressed (`n < 4`) | Lock icon + "Not enough responses to display this anonymously" | This is a *normal* outcome, not an error. |
| Empty (no rows after filtering) | The `empty_reason` text | **Chart.js given empty data paints a blank canvas that looks exactly like a crash.** Without this, every empty chart becomes a bug report. |
| Endpoint missing (404) | Placeholder card | Lets a half-built backend coexist with a finished frontend during phased development. |

---

## 4. Chart styling

These rules apply to every chart. Put the palette in `theme.css` as custom properties and reference them by role — never a raw hex in a component.

### Palette

Assign categorical hues **in fixed order, never cycled**. Slot 1 is always the first series, whatever it happens to be. A filter that removes a series must not repaint the survivors — colour follows the metric, not its rank.

| Slot | Hue | Light | Dark |
|---|---|---|---|
| 1 | blue | `#2a78d6` | `#3987e5` |
| 2 | orange | `#eb6834` | `#d95926` |
| 3 | aqua | `#1baf7a` | `#199e70` |
| 4 | yellow | `#eda100` | `#c98500` |
| 5 | magenta | `#e87ba4` | `#d55181` |
| 6 | green | `#008300` | `#008300` |
| 7 | violet | `#4a3aa7` | `#9085e9` |
| 8 | red | `#e34948` | `#e66767` |

This ordering is validated as colourblind-safe for adjacent pairs in both modes — **it is a safety mechanism, not a taste choice.** Do not reorder it and do not add a ninth colour; cap series at eight and fold the rest into "Other".

### Chrome and ink

| Role | Light | Dark |
|---|---|---|
| Chart surface | `#fcfcfb` | `#1a1a19` |
| Page plane | `#f9f9f7` | `#0d0d0d` |
| Primary ink | `#0b0b0b` | `#ffffff` |
| Secondary ink | `#52514e` | `#c3c2b7` |
| Muted (axis labels) | `#898781` | `#898781` |
| Gridline | `#e1e0d9` | `#2c2c2a` |
| Baseline / axis | `#c3c2b7` | `#383835` |

### Status colours — reserved, never a series

Used only for KPI deltas and disparity flags, always with a word or arrow beside them so colour is never the only signal:

| Role | Hex |
|---|---|
| good | `#0ca30c` |
| warning | `#fab219` |
| serious | `#ec835a` |
| critical | `#d03b3b` |

### Rules that apply everywhere

- **Never a dual-axis chart.** Two measures on two y-scales is the most common charting mistake. Everything here normalizes to 0–100, so one axis always suffices.
- **Pin the y-axis to 0–100** on every metric chart. Autoscaling makes two charts of the same metric visually incomparable, which is precisely what this dashboard exists to do.
- **A legend is present whenever there are two or more series**; a single-series chart needs none — the title names it.
- **Text wears text tokens, not the series colour.** A coloured mark beside a label carries the identity; the label itself stays in primary or secondary ink.
- **Recessive grid and axes.** Hairline gridlines in the gridline token, no chart junk, no 3D, no shadows.
- **2px lines, ≥8px markers**, 4px rounded bar ends.
- **A tooltip on every chart.** Bar and doughnut get a per-mark tooltip; line gets a crosshair plus tooltip. The only widget without one is the KPI card, which has no plot.
- Every tooltip shows the value **and `n`**, per the anonymity rule that `n` is always visible.

---

## 5. The five default widgets

Because the two surveys are fully separate, each widget is defined **per survey**. The component is the same in both cases; what changes is the spec it is given and, for DISC, whether the data exists at all.

### 5.1 DISC profile

**Survey 1** — `GET /api/metrics/disc` and `GET /api/metrics/me`.

A radar with four axes (D, I, S, C) and two datasets:

| Dataset | Colour | Fill |
|---|---|---|
| "You" | slot 1 blue | 20% alpha |
| "Team mean" | slot 2 orange | 20% alpha |

**Pin the radial axis explicitly to `min: 0, max: 100, stepSize: 25`.** Chart.js autoscales the radial axis by default, which means a person scoring 20/25/22/24 and a person scoring 80/95/85/92 produce *identical-looking* charts. This will happen if the axis is left unset, and it silently destroys the widget's meaning.

Beside the radar: a doughnut of the DISC **shares** (which sum to 100) and the primary-style label. Both are shown because they answer different questions — the radar says how strong each dimension is, the doughnut says what the mix is. See [DATA_MODEL.md](./DATA_MODEL.md) § 8.

**A caveat line is mandatory beneath the widget**, in secondary ink:

> Indicative only — two items per dimension is a thin instrument, not a validated DISC assessment.

This is not optional polish. The app presents psychological profiles to managers about their teams; presenting an eight-question inference with the confidence of a clinical instrument is the kind of thing that gets acted on badly.

**Survey 2** — DISC is not derivable. The same component, survey-gated on `available: false`, renders a **Working Style** doughnut instead: the distribution of `s2.personal_style` and `s2.preferred_working_culture` choices across the team. If those items have no data, it shows "DISC is not collected in this survey".

Do **not** map `s2.personal_style` onto DISC dimensions.

### 5.2 KPI cards

`GET /api/metrics/kpis`. A row of five cards.

| Survey | Metrics |
|---|---|
| `s1` | Domain Knowledge, Teamwork & Collaboration, **Cognitive Load** *(lower is better)*, Problem-Solving Confidence, Overall Productivity |
| `s2` | Wellbeing, Productivity, Balance, **Cognitive Load** *(lower is better)*, Collaboration |

Each card:

```
┌──────────────────────────┐
│ Cognitive Load & Stress  │   ← label, secondary ink
│                          │
│ 78                       │   ← value 0-100, large, primary ink
│ ▲ 12  vs round 2         │   ← delta, coloured by direction
│ n = 6                    │   ← muted ink
└──────────────────────────┘
```

Two rules that are easy to get backwards:

- **Colour the delta by `direction`, never by sign.** Cognitive Load rising 12 points is *bad* — that arrow is `critical` red, even though the number went up. Productivity rising 12 points is `good` green. The API sends `direction` for exactly this reason.
- **Never invert the number itself.** A cognitive load of 78 displays as 78. Only the colour and the axis label carry the "lower is better" meaning. See [DATA_MODEL.md](./DATA_MODEL.md) § 1 for why storing an inverted value is a trap.

When `delta_vs_previous_round` is `null`, render **`—`**, not `0`. Zero means "no change", which is a different and false statement.

### 5.3 Evolution tracker

`GET /api/metrics/evolution`. A line chart, one line per selected metric.

- **X axis is `round` as an ordinal category, not a date.** `submitted_at` is ingest time — for a historical upload it says when someone imported a spreadsheet, which is not when the team felt that way.
- Y axis pinned 0–100.
- Default series: the five KPI metrics for the current scope. A multi-select above the chart changes them.
- `spanGaps: false`, so a round with no data renders as a **gap**, not a line dropping to zero.
- Each point's tooltip shows the value and that round's `n`.

**The single-round case matters and will be the state on day one.** With only one round of data a line chart is a single dot, or nothing at all. Instead, render a **bar chart of the current values** plus the message:

> Collect another round to see trends.

Without this, the widget ships looking broken to the first person who ever opens the app.

### 5.4 Inter-team disparity check

`GET /api/metrics/disparity`. A **horizontal** grouped bar — teams on the y axis, mean on the x axis.

- **One metric at a time, chosen by a dropdown.** Simpler to read and to build than multi-metric grouping, and the question "which team is struggling with X" is a one-metric question.
- Teams sorted by value, descending.
- A dashed reference line at the overall mean.
- Teams with `n < 4` are omitted, with a footnote: "2 teams hidden — too few responses."

**The widget must show the statistic, not just the bars.** Beneath the chart:

```
Spread: 21 pts   ⚠ flagged
Biggest gap: Cognitive Load & Stress Level, 21 pts
```

A chart of team bars with no spread number does not answer "is there a disparity", which is the widget's entire purpose. An implementer given only "grouped bar by team" will produce the bars and stop — hence this paragraph.

**Role behaviour**: a `team_member` sees their own team labelled "Your team" and every other team as "Team A", "Team B", … assigned in value order so the anonymous labels carry no identity. `stakeholder` and `super_user` see real names.

### 5.5 AI insights

`GET /api/ai/insights`. A text card, not a chart.

- 3–5 bullets.
- A "generated at" timestamp and a **Refresh** button (`POST /api/ai/insights/refresh`).
- Served from cache, so opening the dashboard never waits on the model.
- With no API key: "AI is not configured", and the refresh button is hidden.

This is a *different feature* from the right sidebar. The sidebar generates charts and the model never sees data; this card generates text from an aggregated, already-suppressed digest. See [AI_SPEC.md](./AI_SPEC.md) § 7.

---

## 6. Survey pages

### 6.1 The in-app form — `/survey/:surveyId`

Rendered entirely from `GET /api/surveys/{survey_id}/schema`. No question text is hardcoded in React.

Group items by `section`, with the section name as a heading. Branch the input on the survey's `scale.kind` and the item's `type`:

| Kind / type | Input |
|---|---|
| `likert5` | A row of 5 radio buttons with the anchor labels beneath |
| `rating10` | A row of 10 buttons, 1–10 |
| `slider100` | A range input with the live value shown |
| `categorical` | A `<select>` from the item's `options` |

**For a peer-rated survey (`s2`)**, the form first asks who is being rated, then submits one answer set per subject. The `rating_model` field on the schema tells the form which mode to use — do not hardcode it per survey id.

Client-side: check every item is answered before enabling submit. Then `POST` and show a confirmation with the round it was filed under.

### 6.2 Admin CSV upload — `/admin`

**As of Phase 7, `team_member` and `super_user`** (was `super_user`-only). The upload form itself is unchanged for either role; what differs is scope, enforced server-side, not in this UI: a `team_member`'s upload always lands under their own team regardless of what the CSV's team column says (see [API_SPEC.md](./API_SPEC.md)'s upload endpoint).

1. File input.
2. **A required round label.** Not optional, no default — see [DATA_MODEL.md](./DATA_MODEL.md) § 5.
3. A preview table of detected column → item-key mapping, including which column (if any) identifies the person. Columns that mapped to nothing, and columns typed `ignore`, are listed explicitly so nothing disappears silently.
4. Upload, then render the result: rows added, rows rejected, and the error list **with row and column named**.

The user list and, for prompt debugging, the AI debug log from `GET /api/ai/debug` stay `super_user`-only within this same page.

**Phase 8: gated behind having a team.** A `team_member` with `user.team_id === ""` sees a notice in place of the upload form — "You need a team before you can upload data," linking to `/profile` — reusing the existing lock-icon `NoticeCard` pattern already used for k-anonymity suppression, rather than a new component. This mirrors the server's `require_team()` 403 (see [API_SPEC.md](./API_SPEC.md) § 2); the client-side notice exists to explain the block, not to be the block itself. `Survey.jsx` (§ 6.1) gets the identical notice for the identical reason, since form submission is gated by the same dependency.

### 6.3 Sign-up (Phase 7; team picker removed in Phase 8)

Reached by toggling out of the logged-out `Login` view (see § 2's Routes note), not a separate routed page. Fields: name, email, password. Client-side, reuse `Login.jsx`'s existing style classes (`login-page`, `login-form`, `login-brand`, `login-error`) so the two forms read as one flow, not two designs.

On success, `AuthContext.signup()` logs the new account straight in — no separate "now log in" step. On a duplicate email, show the server's 409 message inline the same way `Login` shows a bad-password error (`.login-error`), and leave the form's values in place so the user can just change the email rather than retype everything.

**Phase 8:** the team picker described here through Phase 7 is removed. `Signup.jsx`'s hardcoded `TEAMS` const goes with it. Team choice moves entirely to the new `/profile` page (§ 6.4) — the new account lands logged in with no team, exactly like signing up already worked for a `stakeholder`/`super_user` account before Phase 8, except now reachable through self-signup too.

### 6.4 Profile — `/profile` (Phase 8)

Named in § 1/§ 2 since before Phase 7 but never built until this phase. Shows the caller's identity (name, email, role — read-only).

For `role === "team_member"`:

- **No team yet** (`user.team_id === ""`): "You don't have a team yet." A `<select>` populated from `DashboardContext`'s `teams` (§ 2), with a **Join** button calling `PATCH /api/auth/me/team`. Beside it, a separate small form — a name field and a **Create team** button — calling `POST /api/teams` and then, on success, `PATCH /api/auth/me/team` with the returned `team_id`, so creating and joining reads as one action even though it's two calls (see [API_SPEC.md](./API_SPEC.md) § 3 for why they're separate endpoints).
- **Has a team**: shows the team's name (looked up from `teams` by `user.team_id`) and a "Switch team" affordance reusing the same join `<select>`.

For `stakeholder`/`super_user`: identity only, no team section — `PATCH /api/auth/me/team` 403s for both roles, so there is nothing this page could offer them here.

On a successful join/create/switch, `AuthContext`'s `user` updates in place from the endpoint's response (same shape as login/`/me`) — no re-login, no full page reload.

---

## 7. Degradation

Two rules that keep the app usable while it is half-built and after it ships:

- **Every widget degrades to a placeholder card if its endpoint 404s.** A backend phase that has not landed yet leaves a labelled empty card, not a white screen.
- **The dashboard fully loads with the AI down.** The insights card shows a message; everything else is unaffected. The AI is a feature of the dashboard, never a dependency of it.
