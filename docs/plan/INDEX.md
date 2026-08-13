# INDEX.md

Navigation index for `docs/plan/`. See [CLAUDE.md](./CLAUDE.md) for what this directory is for.

## Suggested reading order

`PLAN.md` is the entry point; the rest can be read in this order to build up context before writing code:

1. [`PLAN.md`](./PLAN.md)
2. [`DATA_MODEL.md`](./DATA_MODEL.md)
3. [`API_SPEC.md`](./API_SPEC.md)
4. [`AI_SPEC.md`](./AI_SPEC.md)
5. [`FRONTEND_SPEC.md`](./FRONTEND_SPEC.md)
6. [`EXECUTE.md`](./EXECUTE.md)
7. [`STATUS.md`](./STATUS.md)

## Files

| Path | Purpose |
|---|---|
| `PLAN.md` | Top-level architecture doc — what HCD is, the locked design decisions, repo layout, stack, roles, and data sources. Start here. |
| `DATA_MODEL.md` | Defines `survey_schema.json`, the long-format response table, the ingest pipeline, the anonymity rules (k-anonymity, pseudonymization, etc.), and all metric math (DISC, normalization, KPI deltas). |
| `API_SPEC.md` | Full REST API reference — every FastAPI endpoint with request/response shapes and a per-role permission matrix. |
| `AI_SPEC.md` | The NVIDIA NIM AI integration — why the AI emits a validated `ChartSpec` JSON instead of raw code, the NIM client, system prompt design, and failure-mode guards. |
| `FRONTEND_SPEC.md` | React frontend spec — page layout, routing/state, chart rendering path, styling/palette rules, and the default dashboard widgets. |
| `EXECUTE.md` | Phase-by-phase build checklist with acceptance criteria per phase. |
| `STATUS.md` | Live progress tracker — phase completion, blockers, open assumptions, and decisions changed during implementation. |

Source material for the survey schema lives outside this folder at [`docs/surveys/SURVEY_EXAMPLE.md`](../surveys/SURVEY_EXAMPLE.md).
