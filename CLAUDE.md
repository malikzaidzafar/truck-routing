# CLAUDE.md

Working rules for this repository. Read before changing anything.

## What this is

A React + Django app that recommends the safest truck route for the weather, the load and the departure time. [`ARCHITECTURE.md`](ARCHITECTURE.md) is the source of truth for design and rules; [`PHASES.md`](PHASES.md) is the source of truth for what gets built next. When code and docs disagree, fix one of them in the same change.

The brief is the spec. "Prioritize correctness and clarity over extra features."

## Hard rules

### Backend
- **All logic lives in `backend/services/`.** Never in views, serializers, URL modules or settings.
- `api/urls.py` maps URLs to views, nothing else.
- Views are ≤ 15 lines: parse the request, call **one** `services.*` function, return the result.
- Serializers describe shape only (types, required fields). No business rules.
- `services/domain/` is pure: standard library only, no Django, no I/O. mypy `--strict`, 100 % line + branch coverage.
- Layering (`ARCHITECTURE.md` §3.2) is enforced by `import-linter` and `tests/test_architecture.py`. Don't weaken either to make a change pass.
- No magic numbers. Brief thresholds live in `services/domain/rules.py`, hours-of-service constants in `services/domain/hos_rules.py`, everything configurable in validated settings.
- Every outbound call has a timeout and maps to a typed error. No bare `except`, no `print`.

### Frontend
- **No `.tsx` file over 100 lines.** Hooks and `.ts` modules ≤ 150. Split the component; don't raise the limit.
- Components render and wire events only. Behaviour goes in hooks, pure logic in `model/` or `lib/`.
- Only `api/hooks` imports the API client. Components never call `fetch`.
- Server state in TanStack Query, UI state in zustand; never copy one into the other.
- Slider-driven layers subscribe to `timeStore` outside React. Scrubbing must cause 0 requests and 0 panel re-renders.
- TypeScript strict: no `any`, no `@ts-ignore`.
- No raw hex or px in components. Colours come from `tokens.css` and `riskTokens.ts`.

### Domain
- Unknown is never Low.
- Rain 1.00 in/hr and snow 3.0 in/hr are Severe, not No Travel. Load rules are strict `>`.
- Units come from the provider's `hourly_units`; never assume them.
- Times are UTC internally and shown in the local time of each point.
- Simulated weather is always labelled "Simulated weather" in the UI.

### UI
- Risk is shown with colour **and** shape **and** a text label. Text is never set in a risk colour.
- Follow `ARCHITECTURE.md` §4.4. Banned: cream + terracotta, black + acid green, identical rounded cards with grey shadows, gradient washes, all-caps eyebrow labels, middle-dot meta strings, arrows on buttons, monospace data labels, entrance animations on every section.
- Sentence case. Driver vocabulary: Trip, Route A/B/C, Checkpoint, Rest stop, Fuel stop, No Travel, Risk.

## Testing

- Every rule from the brief has a test named after the decision, e.g. `test_rain_exactly_1_00_is_severe_not_no_travel`, and a docstring quoting the brief line it implements.
- Tests never touch the network: providers are injected and run on recorded fixtures.
- Time-dependent tests freeze time (`time-machine`).
- Don't mark anything done without running it. Report the command and its real output.

## Workflow

- Work one phase at a time, in `PHASES.md` order. A phase is done only when its exit criteria are met and CI is green; then update its status marker.
- No stubs, placeholders, `TODO`s, dead code or commented-out code.
- No new dependency without a reason, and ask before adding one.

## Commands

Backend, from `backend/`:

| Task | Command |
|---|---|
| Install | `uv sync` |
| Run | `DJANGO_DEBUG=1 uv run python manage.py runserver` |
| Test with coverage | `uv run pytest --cov` |
| Lint and format | `uv run ruff check . && uv run ruff format .` |
| Types | `uv run mypy` |
| Layering contracts | `uv run lint-imports` |
| Regenerate the OpenAPI schema | `DJANGO_DEBUG=1 uv run python manage.py spectacular --format openapi-json --validate --fail-on-warn --file openapi.json` |
| Re-record provider fixtures | `uv run python scripts/record_fixtures.py` (TomTom needs `TOMTOM_API_KEY`) |
| Re-record the scenario routes | `uv run python scripts/record_scenarios.py` (OSRM, network) |

Frontend, from `frontend/`:

| Task | Command |
|---|---|
| Install | `npm install` |
| Run (proxies `/api` to `localhost:8000`) | `npm run dev` |
| Test | `npm test` |
| Lint, format, types | `npm run lint`, `npm run format`, `npm run typecheck` |
| Regenerate API types (after the schema) | `npm run gen:api` |
| Build | `npm run build` |
| End-to-end, axe and visual tests (starts the API and a production build) | `npm run e2e` |
| Re-record the visual tests' plan, then their screenshots | `RECORD_HAR=1 npx playwright test visual && npx playwright test visual --update-snapshots` |
| Performance budgets, written to `perf-report.json` (quiet machine, GPU) | `npm run perf` |
| Lighthouse CI (API running on 8000) | `npm run lighthouse` |

After changing an endpoint, regenerate the schema and then the API types; CI fails if either is stale.

## Git

- One branch per phase, named by type: `docs/foundation`, `chore/scaffold`, `feat/domain-services`, `feat/providers-api`, `feat/design-system`, `feat/core-ui`, `feat/heatmap-time-dock`, `feat/hos`, `feat/rest-planning`, `feat/scenarios`, `chore/polish`, `test/verification`, `docs/submission`.
- Conventional Commits (`feat(risk): ...`, `fix(hos): ...`, `docs: ...`), one logical change per commit, imperative mood.
- Commits are authored by the repository owner's git identity, with no extra trailers.
- Never commit or push without the owner's go-ahead.

## Never

- Commit secrets, `.env` files or API keys. Keys live in the environment; `.env.example` lists the names.
- Paste or echo API keys in chat or logs.
- Show simulated or fallback data without labelling it.
