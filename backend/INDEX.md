# INDEX.md

Navigation index for `backend/`. See [CLAUDE.md](./CLAUDE.md) for the coding conventions this directory follows.

## Directory tree

```
backend/
├── __init__.py
├── config.py
├── data_store.py
├── main.py
├── scope.py
├── data/
│   ├── survey_responses.csv
│   ├── survey_schema.json
│   └── users.csv
├── services/
│   ├── __init__.py
│   ├── auth/
│   │   ├── __init__.py
│   │   ├── dependencies.py
│   │   ├── routes.py
│   │   ├── security.py
│   │   └── service.py
│   └── metrics/
│       ├── __init__.py
│       ├── routes.py
│       └── service.py
└── tools/
    ├── __init__.py
    └── generate_synthetic_data.py
```

## Files

| Path | Purpose |
|---|---|
| `__init__.py` | Empty. Marks `backend` as an importable package. |
| `config.py` | Loads `.env`, resolves `DATA_DIR`, and defines tunable constants (`MIN_N`, `MIN_RATERS`, `DISPARITY_THRESHOLD`, `MAX_SERIES`, `CURRENT_ROUND`, `HCD_SECRET`, `TOKEN_MAX_AGE_SECONDS`). |
| `data_store.py` | Flat-file CSV persistence: `read_table`, `write_table`, `append_rows`. No database. |
| `main.py` | FastAPI app entrypoint. Sets up CORS, mounts the auth and metrics routers, defines `GET /api/health`. |
| `scope.py` | `Scope` dataclass carrying `user_id`, `role`, `team_id`, and visibility flags — the permission context passed into service methods, built by `services/auth/dependencies.py`'s `get_scope`. |
| `services/__init__.py` | Empty. Package marker. |
| `services/auth/security.py` | Password hashing (pbkdf2) and the `itsdangerous` token serializer. |
| `services/auth/service.py` | `AuthService` — `login()` verifies email/password against `users.csv`; `get_user_from_token()` decodes a bearer token back into a user. |
| `services/auth/dependencies.py` | FastAPI dependencies: `get_current_user` (401 on a bad/missing/expired token), `require_role(*roles)` (403 gate, ready for Phase 4's upload route), `get_scope` (builds `Scope` from the caller's role). |
| `services/auth/routes.py` | `APIRouter` for `/api/auth/*`: `POST /login`, `GET /me`. |
| `services/metrics/__init__.py` | Empty. Package marker. |
| `services/metrics/routes.py` | `APIRouter` for `/api/metrics/*`: `kpis`, `disc`, `me`, `evolution`, `disparity`. Every route depends on `get_scope`, so a missing/invalid token 401s automatically. |
| `services/metrics/service.py` | `MetricsService` — the metrics computation engine (means, deltas, DISC profiles, evolution trends, team disparity), with k-anonymity/rater-count privacy suppression and the `Scope`-based team narrowing / disparity anonymization from Phase 3. |
| `tools/__init__.py` | Empty. Package marker. |
| `tools/generate_synthetic_data.py` | Standalone script generating reproducible synthetic `users.csv` (including `salt`/`password_pbkdf2` and one `stakeholder` + one `super_user` account, demo password `hcd-demo`) and `survey_responses.csv` for local dev/testing. |
| `data/survey_schema.json` | Defines the two surveys (`s1` self-rated, `s2` peer-rated): items, scales, DISC dimension mapping. |
| `data/users.csv` | Synthetic user table (id, name, email, team, role, salt, password hash). |
| `data/survey_responses.csv` | Long-format synthetic survey response data. |

## Architecture notes

- **Microservices live under `services/`**, one folder per service (per `backend/CLAUDE.md`). `services/auth/` and `services/metrics/` exist so far; new services get their own folder and are wired into `main.py` the same way.
- **Auth is real as of Phase 3** — every `/api/metrics/*` route derives its `Scope` from a bearer token via `get_scope`; `team_member` is narrowed to their own team and sees other teams anonymized in the disparity widget, `stakeholder`/`super_user` see everything by real name. `require_role` exists for endpoints that need to reject a role outright (none yet — Phase 4's upload route is the first).
- **Privacy rules** (k-anonymity via `MIN_N`, rater-count gating via `MIN_RATERS`) are enforced in `MetricsService` and documented in [`docs/plan/DATA_MODEL.md`](../docs/plan/DATA_MODEL.md).
- Full API contract: [`docs/plan/API_SPEC.md`](../docs/plan/API_SPEC.md).
