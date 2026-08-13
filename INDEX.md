# INDEX.md

Top-level navigation index for the HCD (Human Centric Data) dashboard app. See [CLAUDE.md](./CLAUDE.md) for the project's conventions.

## Directories

| Path | Purpose |
|---|---|
| [`backend/`](./backend/INDEX.md) | FastAPI microservices backend (Python). See its own index for the full file list. |
| `frontend/` | React 19 + Vite dashboard frontend. No `CLAUDE.md` exists here yet, so it's summarized below instead of getting its own index. |
| [`docs/`](./docs/INDEX.md) | Project documentation and planning specs. See its own index for the full file list. |

## Frontend summary (`frontend/`)

```
frontend/
├── index.html, package.json, vite.config.js, .oxlintrc.json
├── public/                  # favicon.svg, icons.svg
└── src/
    ├── App.jsx, main.jsx, chartSetup.js, theme.js, theme.css
    ├── api/client.js         # fetch wrapper (attaches the bearer token) + typed calls to the FastAPI backend
    ├── context/               # global state: AuthContext (user/token/login/logout), DashboardContext (filters)
    ├── layout/                # TopNav, LeftSidebar, RightSidebar, MainLayout (the nav bar / page shell)
    ├── pages/                  # Login
    └── widgets/                # KpiCards, DiscProfile, DisparityCheck, EvolutionTracker, AiInsightsPlaceholder, PlaceholderCard
```

- **Stack:** React 19, Vite, Chart.js / `react-chartjs-2`. `react-router-dom` is installed but not yet used — `App.jsx` switches between `Login` and the dashboard shell on auth state instead of routing.
- **State:** held in `context/AuthContext.jsx` (logged-in user, token in `localStorage`, `login()`/`logout()`) and `context/DashboardContext.jsx` (survey/team/round filters). The role in `AuthContext` is presentation only — see `PLAN.md` § 6.
- **Backend integration:** `src/api/client.js` calls `http://localhost:8000/api/*`, matching the routes in [`backend/services/metrics/routes.py`](./backend/services/metrics/routes.py) and [`backend/services/auth/routes.py`](./backend/services/auth/routes.py), documented in [`docs/plan/API_SPEC.md`](./docs/plan/API_SPEC.md).
- **Spec:** [`docs/plan/FRONTEND_SPEC.md`](./docs/plan/FRONTEND_SPEC.md) is the authoritative design doc cited directly in the frontend source comments.

## Root files

| Path | Purpose |
|---|---|
| `CLAUDE.md` | Project-wide role, coding conventions, and backend/frontend/environment rules. |
| `.env.example` | Template env vars (`NVIDIA_BASE_URL`, `NVIDIA_API_KEY`, `NVIDIA_MODEL`, `HCD_SECRET`). Copy to `.env` (gitignored) with real values. |
| `.gitignore` | Ignores `.env`, `__pycache__/`, `node_modules/`, `dist/`, `*.pyc`. |
| `environment.yaml` | Conda env `hcd` (Python 3.13) — the primary way to install backend dependencies. |
| `requirements.txt` | Pip mirror of `environment.yaml`'s dependency list. Keep both in sync per `CLAUDE.md`. |
