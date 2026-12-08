# Phases

The build runs in 13 phases. A phase starts only when the previous phase's exit criteria are met. Every phase ends with green CI and a push. From Phase 2 onwards the app stays deployed.

**Gate phases (★)** also pass a review before moving on:
1. A code review of the phase's diff, with the findings fixed.
2. A simplification pass.
3. Visual QA: screenshots at 1440, 1024 and 390 px in light and dark, checked against the design rules in `ARCHITECTURE.md` §4.4.
4. A walkthrough of what was built and why.

Status: ☐ not started, ◐ in progress, ☑ done.

---

## Phase 1: Foundation docs ☑
**Goal:** agree on what is built and how, before any code.
**Deliverables:**
- `ARCHITECTURE.md`: system design, layering rules, domain model, decisions.
- `PHASES.md`: this file.
- `README.md`: project skeleton.
- `CLAUDE.md`: working rules for this repository.

**Exit criteria:** all four are reviewed and approved.

## Phase 2: Scaffold & deploy ◐
**Goal:** a working path from commit to live URL.
**Deliverables:**
- Django (`backend/`) and Vite + React + TypeScript (`frontend/`) skeletons in the layout of `ARCHITECTURE.md` §3.1 and §4.1.
- Tooling:
  - backend: ruff, mypy, `import-linter` contracts, the architecture test;
  - frontend: ESLint with `max-lines` and `no-restricted-imports`, prettier;
  - pre-commit.
- GitHub Actions CI.
- `Dockerfile` and `docker-compose.yml` (api, web, redis).
- A hello-world deployed to Render (API) and Vercel (web, with the `/api` rewrite).
- A provider probe script, and recorded fixtures for TomTom, Photon, NWS and Open-Meteo.

**Exit criteria:** the live URL serves; CI is green with the architecture rules active; fixtures are committed.

## Phase 3: Domain services ☑
**Goal:** the rules engine, correct and proven.
**Deliverables:** `services/domain/` with tests:
- `rules.py`, `units.py`, `geo.py`;
- `risk.py`, `advisories.py`, `coverage.py`, `hour_selection.py`;
- `schedule.py` (continuous driving), `ranking.py`.

**Exit criteria:**
- 100 % line and branch coverage of `services/domain/`, and mypy `--strict` clean.
- Every band edge and load-rule edge from the brief has a named test.

## Phase 4: Providers, planning & API ☑
**Goal:** real trips scored end to end.
**Deliverables:**
- `services/routing`: TomTom, OSRM, near-duplicate removal, detours, the detour cap.
- `services/weather`:
  - Open-Meteo, in browser contract and server mode;
  - NWS, the lattice, validation of browser-supplied series.
- `services/places`: Photon with the places filter, Nominatim, time zones.
- `services/planning`: input validation, `prepare`, `evaluate`, heatmap prepare/evaluate.
- Thin `api/` views, the error envelope, throttles, caches, OpenAPI docs.

**Exit criteria:**
- Chicago → Denver returns 3 distinct ranked routes.
- Every view is ≤ 15 lines.
- Contract tests pass on the recorded fixtures.

## Phase 5: Design system & shell ☑
**Goal:** the look is settled before any feature UI.
**Deliverables:**
- `tokens.css` (light and dark), `riskTokens.ts`, the Overpass font.
- The icon sprite (6 risk shapes and route shields).
- Muted basemap styles.
- The layout shell: trip panel, map, time dock, mobile bottom sheet, tablet drawer.

**Exit criteria:** the shell matches the layout at 1440, 1024 and 390 px in both themes, and the Playwright screenshots are recorded.

## Phase 6: Core UI ◐
**Goal:** plan a trip and read the answer.
**Deliverables:**
- Trip form with place search (combobox).
- Browser weather fetch.
- Verdict and "why this route".
- Route comparison rows.
- On the map: route lines coloured by risk, route shields, checkpoint shapes, checkpoint tooltip, linked hover.
- Checkpoint table view.

**Exit criteria:** a live trip renders on the deployed site, and every component is ≤ 100 lines.

## Phase 7: Heatmap & time dock ★ ◐
**Goal:** every requirement of the brief is met.
**Deliverables:**
- Heatmap prepare/evaluate.
- The worker that renders the hourly frames.
- The time dock: slider, play button, playhead.
- Crossfade between hours, layer toggle (risk, wind, rain, snow), truck markers.

**Exit criteria:**
- Every requirement of the brief is verified on the live app.
- Scrubbing the slider makes 0 network requests.
- The gate review is passed.

## Phase 8: Hours of service ☑
**Goal:** ETAs that include the stops a truck must legally make.
**Deliverables:**
- `services/domain/hos.py` with tests.
- The pipeline switched to `HosSchedule`.
- Hours-of-service rows in the time dock.
- Optional inputs for the driver's starting hours.

**Exit criteria:** the HOS rule tests pass, and trips under 8 h of driving are identical to continuous driving.

## Phase 9: Rest planning ★ ◐
**Goal:** plan the required rest stops around the weather.
**Deliverables:**
- `services/domain/rest_planner.py` with tests.
- The continuous-vs-HOS comparison toggle.
- The risk strip.
- Earliest safe departure when every route is blocked.
- Advisories.

**Exit criteria:** in the storm test case, the planner reaches 0 Severe miles without breaking any hours-of-service rule, and the gate review is passed.

## Phase 10: Scenarios & examples ☑
**Goal:** a convincing demo on a calm day.
**Deliverables:**
- 4 simulated scenarios with fixtures:
  - "Wyoming wind";
  - "Rest stop dodges a storm";
  - "Lake-effect snow";
  - "Everything blocked".
- A persistent "Simulated weather" banner.
- Example trips on the empty state.

**Exit criteria:** all four scenarios work with no API keys and no network access.

## Phase 11: Polish ★ ◐
**Goal:** a finished product feel.
**Deliverables:**
- Every UI state in the state inventory.
- The route draw-in on load.
- Reduced motion, forced colours, keyboard shortcuts.
- Shareable URLs, a copy pass, mobile refinement.

**Exit criteria:** every state is checked in both themes at 3 viewports, and the gate review is passed.

## Phase 12: Verification ◐
**Goal:** proof instead of claims.
**Deliverables:**
- Playwright end-to-end tests, visual regression and axe checks.
- A slider performance sweep, written to `perf-report.json`.
- Lighthouse CI.
- A cold-start check in a private window, and a check on a real phone.

**Exit criteria:** every budget in `ARCHITECTURE.md` §4.3 is met, and the measurements are committed.

## Phase 13: Submission ◐
**Goal:** ship it.
**Deliverables:**
- The final README: GIF, screenshots, measured numbers.
- The Loom walkthrough.
- The submission message.

**Exit criteria:** the live link, the repository and the Loom are submitted.
