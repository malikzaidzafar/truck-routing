# Weather-aware truck routing

Pick the safest truck route for the weather, the load and the departure time.

![Planning a Salt Lake City to Omaha trip, then playing the 48 hours of forecast along the corridor](docs/demo.gif)

A driver enters an origin, a destination, a departure time and a load weight. The app compares three truck routes, forecasts the weather the truck will meet **at the time it reaches each checkpoint**, scores the risk with the wind, rain, snow and load rules, and recommends a route with the reason it won. A corridor heatmap with a 0–48 hour slider shows how the weather moves along the trip.

| | |
|---|---|
| Live app | Not deployed yet. It waits on the Render and Vercel accounts. |
| Walkthrough | Not recorded yet. |
| API docs | `/api/docs` on any running API |

## Try it without waiting for weather

Four demo scenarios plan instantly and always show the same story. Their storms are made up and always labelled **Simulated weather**; the routes are real, recorded from OSRM.

| Scenario | What it shows |
|---|---|
| Wyoming wind | 40 mph south-westerlies on I-80. A 42,000 lb load turns them Severe, so Route C, the detour north, wins. |
| Rest stop dodges a storm | The driver's required rest is placed so the truck sits out the storm instead of driving into it. |
| Lake-effect snow | Every route meets some snow. The app picks the least risky one and says it still has Severe miles. |
| Everything blocked | Every route meets No Travel conditions. The app says don't drive, and offers the earliest later departure that works. |

## What it does

- **Three truck routes** from a truck-aware routing API. Near-duplicates are removed, and detour alternatives are added when fewer than three distinct routes exist.
- **Weather at the truck's arrival time.** Checkpoints every 10, 25 or 50 miles each get the forecast for the hour the truck reaches them, in that place's local time.
- **Risk from the brief's rules.** Wind, rain and snow thresholds plus the load-weight rules. Missing data is shown as *Unknown*, never as safe.
- **A recommendation with its reason.** Routes are ranked by fewest Severe miles, then High miles, then average risk, then travel time. Routes with No Travel conditions are never recommended.
- **A map with everything on it.** Routes, checkpoints, risk levels, ETAs and route summaries. Risk is always a colour, a shape and a word, never colour alone.
- **Corridor heatmap** with a 0–48 hour forecast slider. Scrubbing it makes no network requests.

### Beyond the brief
- **Hours of service.** A truck can't drive for 30 hours straight: it must stop for a 30-minute break after 8 hours of driving and a 10-hour rest after 11. ETAs include these legally required stops, so each checkpoint is checked against the weather for the hour the truck will really be there.
- **Rest planning around the weather.** When a storm sits on the route, the app chooses where and when the driver takes the required rest, so the truck waits it out instead of driving into it.
- **Shareable trips**, keyboard shortcuts for routes, hours and playback, light and dark themes, reduced motion and forced colours, and a layout for desktop, tablet and phone.

<table>
  <tr>
    <td><img src="docs/screenshots/heatmap-desktop-light.png" alt="The wind storm on the corridor at 2 PM, with the trucks on each route" width="560"></td>
    <td><img src="docs/screenshots/planned-desktop-dark.png" alt="The same plan in the dark theme" width="560"></td>
  </tr>
  <tr>
    <td colspan="2" align="center"><img src="docs/screenshots/planned-phone-light.png" alt="The phone layout: the map, the time dock and the verdict in a bottom sheet" width="240"></td>
  </tr>
</table>

## Measured

All of these are checked by tests you can run yourself. The performance and Lighthouse rows are ranges over repeated runs on an otherwise idle Intel UHD laptop.

| | Result | Budget |
|---|---|---|
| Backend tests | 433 passed, 100% line and branch coverage | 90% gate; the domain rules at 100% |
| Frontend unit tests | 85 passed | |
| End to end | 76 passed: every scenario, every UI state at four sizes in both themes, visual regression | |
| Accessibility | 0 axe violations in every state, light and dark | 0 |
| Lighthouse | 100 in all four categories; LCP 0.2 s, CLS 0, blocking time 0 ms | Performance 90, the rest 100 |
| Initial JavaScript | 71.6 KB gzipped | 180 KB |
| Slider scrub, 48 hours | 59.6 to 60 fps, 95th percentile frame 16.7 to 16.8 ms, 0 network requests, 0 panel DOM changes | 60 fps, under 20 ms, 0, 0 |
| Plan data to first route paint | 87 to 139 ms | 150 ms |
| Heatmap data to first frame | 28 to 38 ms | 300 ms |
| Slowest interaction | 48 to 64 ms | 100 ms |

`npm run perf` writes the latest run to [`frontend/perf-report.json`](frontend/perf-report.json). It needs a quiet machine with a GPU: with another busy browser tab on the same laptop the slider fell to about 45 fps and Lighthouse's blocking time rose to several hundred milliseconds, which is why neither runs in CI. [`ARCHITECTURE.md`](ARCHITECTURE.md) §4.3 and §7 say how each number is measured.

## Tech stack

| Layer | Choice |
|---|---|
| Backend | Python 3.13, Django 5.2, Django REST Framework, drf-spectacular |
| Frontend | React 18, TypeScript (strict), Vite, TanStack Query, zustand, CSS modules on design tokens |
| Map | MapLibre GL, OpenFreeMap tiles |
| Data | TomTom (truck routing), Open-Meteo (forecasts), National Weather Service (fallback), Photon / Nominatim (place search) |
| Quality | pytest, hypothesis, mypy, ruff, import-linter, Vitest, Playwright, axe, Lighthouse CI, GitHub Actions |
| Hosting | Render (API), Vercel (web) |

## Repository layout

```
backend/    Django API: api/ (thin controllers) and services/ (all logic)
frontend/   React app: components ≤ 100 lines, behaviour in hooks, pure logic in model/ and lib/
docs/       The demo GIF and screenshots in this README
```

## Documentation

- [`ARCHITECTURE.md`](ARCHITECTURE.md): system design, request flow, layering rules, domain model and decisions.
- [`PHASES.md`](PHASES.md): build phases with deliverables and exit criteria.
- [`CLAUDE.md`](CLAUDE.md): working rules for this repository.

## Getting started

**Everything in Docker** (needs Docker with the Compose plugin):

```bash
docker compose up --build
```

Then open http://localhost:8080.

**Backend** (needs [uv](https://docs.astral.sh/uv/); it installs Python 3.13 itself):

```bash
cd backend
uv sync
DJANGO_DEBUG=1 uv run python manage.py runserver
```

The API runs on http://localhost:8000, with interactive docs at `/api/docs`. Outside debug mode, set the variables listed in [`backend/.env.example`](backend/.env.example). Real trips need a `TOMTOM_API_KEY` for truck routing; without one the app falls back to OSRM car routes and says so.

**Frontend** (needs Node 22), in a second terminal:

```bash
cd frontend
npm install
npm run dev
```

The app runs on http://localhost:5173 and forwards `/api` to the backend.

### Running the checks

```bash
cd backend && uv run pytest --cov           # 433 tests, 100% coverage
cd frontend && npm test                      # unit tests
cd frontend && npm run e2e                   # end to end, axe and visual; starts the API and a production build
cd frontend && npm run perf                  # budgets, written to perf-report.json (quiet machine, GPU)
cd backend && DJANGO_DEBUG=1 uv run python manage.py runserver 8000   # then, in another terminal:
cd frontend && npm run lighthouse
```

## Attribution

- Map data © [OpenStreetMap](https://www.openstreetmap.org/copyright) contributors (ODbL). Basemap tiles by [OpenFreeMap](https://openfreemap.org).
- Weather data by [Open-Meteo.com](https://open-meteo.com) (CC BY 4.0) and the [National Weather Service](https://www.weather.gov).
- Routing and place search by [TomTom](https://developer.tomtom.com), [OSRM](https://project-osrm.org), [Photon](https://photon.komoot.io) and [Nominatim](https://nominatim.org).
- Typeface: [Overpass](https://overpassfont.org) (SIL Open Font License).
