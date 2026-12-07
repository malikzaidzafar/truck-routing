# Weather-aware truck routing

Pick the safest truck route for the weather, the load and the departure time.

A driver enters an origin, a destination, a departure time and a load weight. The app compares three truck routes, forecasts the weather the truck will meet **at the time it reaches each checkpoint**, scores the risk with the wind, rain, snow and load rules, and recommends a route with the reason it won. A corridor heatmap with a 0–48 hour slider shows how the weather moves along the trip.

> **Status: in development, Phase 1 of 13 complete** (see [`PHASES.md`](PHASES.md)).
> The live app, the walkthrough video and the setup instructions are added as the phases complete.

| | |
|---|---|
| Live app | _coming in Phase 2_ |
| Walkthrough | _coming in Phase 13_ |
| API docs | `/api/docs` on the live app, _from Phase 4_ |

## What it does

- **Three truck routes** from a truck-aware routing API. Near-duplicates are removed, and detour alternatives are added when fewer than three distinct routes exist.
- **Weather at the truck's arrival time.** Checkpoints every 10, 25 or 50 miles each get the forecast for the hour the truck reaches them, in that place's local time.
- **Risk from the brief's rules.** Wind, rain and snow thresholds plus the load-weight rules. Missing data is shown as *Unknown*, never as safe.
- **A recommendation with its reason.** Routes are ranked by fewest Severe miles, then High miles, then average risk, then travel time. Routes with No Travel conditions are never recommended.
- **A map with everything on it.** Routes, checkpoints, risk levels, ETAs and route summaries.
- **Corridor heatmap** with a 0–48 hour forecast slider. Scrubbing it makes no network requests.

### Beyond the brief
- **Hours of service.** A truck can't drive for 30 hours straight: it must stop for a 30-minute break after 8 hours of driving and a 10-hour rest after 11. ETAs include these legally required stops, so each checkpoint is checked against the weather for the hour the truck will really be there.
- **Rest planning around the weather.** When a storm sits on the route, the app chooses where and when the driver takes the required rest, so the truck waits it out instead of driving into it.

## Tech stack

| Layer | Choice |
|---|---|
| Backend | Python 3.13, Django 5.2, Django REST Framework, drf-spectacular |
| Frontend | React 18, TypeScript (strict), Vite, TanStack Query, zustand, Tailwind |
| Map | MapLibre GL, deck.gl, OpenFreeMap tiles |
| Data | TomTom (truck routing), Open-Meteo (forecasts), National Weather Service (fallback), Photon / Nominatim (place search) |
| Quality | pytest, hypothesis, mypy, ruff, import-linter, Vitest, Playwright, axe, Lighthouse CI, GitHub Actions |
| Hosting | Render (API), Vercel (web) |

## Repository layout

```
backend/    Django API: api/ (thin controllers) and services/ (all logic)
frontend/   React app: components ≤ 100 lines, behaviour in hooks, pure logic in model/ and lib/
```

## Documentation

- [`ARCHITECTURE.md`](ARCHITECTURE.md): system design, request flow, layering rules, domain model and decisions.
- [`PHASES.md`](PHASES.md): build phases with deliverables and exit criteria.
- [`CLAUDE.md`](CLAUDE.md): working rules for this repository.

## Getting started

Setup instructions arrive with the project scaffold in Phase 2.

## Attribution

- Map data © [OpenStreetMap](https://www.openstreetmap.org/copyright) contributors (ODbL). Basemap tiles by [OpenFreeMap](https://openfreemap.org).
- Weather data by [Open-Meteo.com](https://open-meteo.com) (CC BY 4.0) and the [National Weather Service](https://www.weather.gov).
- Routing and place search by [TomTom](https://developer.tomtom.com), [OSRM](https://project-osrm.org), [Photon](https://photon.komoot.io) and [Nominatim](https://nominatim.org).
- Typeface: [Overpass](https://overpassfont.org) (SIL Open Font License).
