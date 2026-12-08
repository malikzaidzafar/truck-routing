# Architecture

How the weather-aware truck routing app is built, and why. The brief is the spec: where it is ambiguous, the decision is recorded in §6 and pinned by a named test.

**Contents**
1. System context
2. Request flow
3. Backend
4. Frontend
5. Domain model
6. Decisions
7. Quality

---

## 1. System context

```mermaid
flowchart LR
  subgraph Browser["Browser: React, MapLibre"]
    UI[App]
  end
  UI -->|static assets| CDN[Vercel CDN]
  UI -->|"/api/* (rewrite, same origin)"| API[Django + DRF on Render]
  UI -->|weather, free mode| OM[Open-Meteo]
  UI -->|map tiles| OFM[OpenFreeMap]
  API --> TT[TomTom routing + search]
  API --> OSRM[OSRM, routing fallback]
  API --> PH[Photon / Nominatim]
  API --> NWS[National Weather Service, fallback]
  API -->|paid mode only| OMP[Open-Meteo customer API]
  API --> R[(Redis cache)]
```

- The UI is a static build on Vercel's CDN, so it loads instantly even while the API is cold. Vercel rewrites `/api/*` to the Render service, so there is no CORS between the app and its API.
- The API holds every rule: routing, checkpoints, schedules, risk, ranking. API keys stay on the server.
- **There is no database.** Plans, routes, forecasts and place lookups are cached in Redis (LocMem when Redis is absent). Nothing needs to outlive its cache entry.

**Why the browser fetches the weather.** Open-Meteo's free tier is limited per IP (10,000 calls a day). Hosted services share outbound IPs, and a shared IP can hit the daily limit before this app makes a single call. Open-Meteo allows cross-origin `POST` from any origin, so in free mode each user's browser fetches the forecast with its own quota, and the server validates what comes back (§2). With `OPEN_METEO_API_KEY` set, the server fetches instead and the browser step disappears.

## 2. Request flow

```mermaid
sequenceDiagram
  participant B as Browser
  participant A as API
  participant O as Open-Meteo
  B->>A: POST /api/plan/prepare (trip)
  A->>A: validate, route, time profile, checkpoints
  A-->>B: routes, checkpoints, weather_request, prepare_id
  B->>O: POST forecast batches (≤ 200 points each, parallel)
  O-->>B: hourly series + hourly_units
  B->>A: POST /api/plan/evaluate (prepare_id, weather)
  A->>A: validate weather, schedule, hour selection, risk, coverage, ranking
  A-->>B: ranked plan
```

- **Paid mode:** `prepare` fetches the weather itself and returns the finished plan in one call. The frontend handles both modes.
- **Rate limited:** if the browser gets a 429, it calls `evaluate` with `weather: null`. The server falls back to NWS for checkpoints, and anything still missing becomes `Unknown`. NWS is slow (about 25 s for 140 points, two calls each), so it is a fallback only.
- **Heatmap:** the same two-phase shape (`/api/heatmap/prepare`, browser fetch, `/api/heatmap/evaluate`), requested after the plan renders so it never blocks the routes.

**Pipeline steps:**
1. **Validate** the input (§5.1). Hash it; a plan for the same input in the last 10 min is returned from cache.
2. **Routes.** TomTom truck routing with up to 5 alternatives.
   - Near-duplicates are removed: two routes are duplicates when ≥ 90 % of the shorter route's 1 mi samples lie within 500 m of the other.
   - With fewer than 3 left, detours are requested in parallel through via-points at ±10 % and ±20 % of the trip length, perpendicular to the route at its midpoint. Anything over 1.6× the fastest route's length is dropped.
   - OSRM is the fallback when no TomTom key is set; its durations are scaled to the 65 mph cap.
3. **Time profile** per route: cumulative distance → cumulative driving seconds, from TomTom guidance, or proportional to distance when unavailable.
4. **Checkpoints** at the chosen interval, each with road bearing, local time zone and covered miles.
5. **Weather** per checkpoint, snapped to a 0.05° lattice and de-duplicated across routes. Conversion follows the response's `hourly_units`.
6. **Schedule:** continuous driving, then the hours-of-service baseline, then the rest planner. ETAs come from the schedule, then hour selection, risk, coverage and metrics.
7. **Ranking:** order, recommendation, the "why", advisories and notices.
8. **Response:** geometry simplified with Douglas–Peucker (≤ 1,500 points, 5 decimals), checkpoints, the stop timeline, metrics, and `meta` with per-stage timings, data sources and fallback flags. Each plan writes one structured log line.

## 3. Backend

### 3.1 Layout

**All backend logic lives in `services/`.** URLs only map paths to views. Views only parse the request, call one service function and return its result. Serializers only describe shapes.

```
backend/
  config/                 settings (env-driven, validated at startup), root urls, wsgi
  api/                    CONTROLLERS ONLY, no business logic
    urls.py               URL → view mapping
    views/                one thin view per endpoint (≤ 15 lines, calls exactly one service)
    serializers/          request/response shape only
    errors.py             typed service exceptions → HTTP error envelope
    throttles.py
  services/               ALL LOGIC
    domain/               pure: no Django, no I/O, mypy --strict, 100 % covered
      rules.py  hos_rules.py  units.py  geo.py  risk.py  advisories.py  coverage.py
      hour_selection.py  schedule.py  hos.py  rest_planner.py  ranking.py  types.py
    routing/              protocol.py  tomtom.py  osrm.py  alternatives.py (dedupe, detours, cap)
    weather/              protocol.py  openmeteo.py  nws.py  scenario.py  lattice.py  validation.py
    places/               protocol.py  photon.py  nominatim.py  tomtom_search.py  timezones.py
    planning/             validation.py  prepare.py  evaluate.py  heatmap.py  scenarios.py
    infra/                http.py  cache.py  quotas.py  logging.py  errors.py
  tests/                  mirrors services/; API tests; test_architecture.py
```

### 3.2 Layering rules

Enforced in CI by `import-linter` contracts and `tests/test_architecture.py`.

| Layer | May import | Must not import |
|---|---|---|
| `api` | public functions of `services.planning`, `services.places`, `services.infra.errors`, `services.infra.health` | anything else in `services` |
| `services.*` | each other, as below | `api`, `rest_framework`, `django.http` |
| `services.domain` | the standard library and itself | Django, I/O, providers |
| `services.routing`, `.weather`, `.places` | `domain`, `infra` | `planning` |
| `services.planning` | everything in `services` | `api` |

The architecture test also parses every view with `ast` and fails if a view body exceeds 15 lines or calls anything other than one `services.*` function.

### 3.3 Providers and outbound HTTP

- Each provider family has a `Protocol` (`routing/protocol.py`, `weather/protocol.py`, `places/protocol.py`). Implementations are injected, so tests run on recorded fixtures and never touch the network.
- `weather/scenario.py` serves the simulated storms used by the demo scenarios: each `Storm` moves along timed keyframes, full strength in its core and fading to calm at its edge. Storm hours count from 06:00 at the origin on the departure's local date, so a scenario plays out the same whatever day the demo runs. It needs no keys and no network.
- Every outbound call goes through `infra/http.py`: a timeout, retries with jitter, `Retry-After` honoured, and mapping to the typed errors in §3.4.
- TomTom: `travelMode=truck`, `vehicleWeight` (gross, kg), `vehicleMaxSpeed=105` km/h (≈ 65 mph), `maxAlternatives=2`, `departAt`, `traffic=true`, `routeRepresentation=encodedPolyline`, `instructionsType=coded`. The speed cap matters: without it a truck's Chicago → Denver time is within 1 % of a car's. Two alternatives, not five: measured on Chicago → Denver, five take about 15 s and two about 4.6 s, and detours cover the case where the alternatives turn out to be duplicates. Coded guidance pairs route offsets with travel times; the time profile interpolates linearly between them (gaps can exceed 300 mi on interstates).
- Open-Meteo: `best_match` model, `POST` bodies of ≤ 200 locations, `wind_speed_unit=mph`, `precipitation_unit=inch`, `temperature_unit=fahrenheit`, `timezone=GMT`, and `start_hour`/`end_hour` covering only the trip (one hour either side) rather than whole days, so the browser posts back as little as possible. Trips ending more than 15 days out are `FORECAST_OUT_OF_RANGE`. Open-Meteo labels mph as `mp/h`. Variables: `wind_speed_10m, wind_gusts_10m, wind_direction_10m, rain, showers, snowfall, temperature_2m`.
- NWS: checkpoints only. Its rain and snow are 6-hour totals, labelled "6-hour average" in the UI.
- Places: Photon filtered to places and biased to the US, labelled "City, ST"; Nominatim as fallback. (TomTom Search is not used: Photon is free and good enough, and it keeps the TomTom quota for routing.) Time zones come from `timezonefinder`, offline.

### 3.4 Endpoints and errors

| Endpoint | Purpose |
|---|---|
| `POST /api/plan/prepare` | routes, checkpoints, weather request (or the full plan in paid mode) |
| `POST /api/plan/evaluate` | score a prepared plan with browser-supplied weather |
| `POST /api/heatmap/prepare`, `POST /api/heatmap/evaluate` | corridor heatmap, 49 hourly frames |
| `GET /api/places/suggest?q=` | up to 8 place suggestions with coordinates and time zone |
| `GET /api/scenarios`, `POST /api/plan/prepare` with `scenario` | deterministic simulated scenarios: routes recorded once from OSRM (`planning/scenario_routes/`), storms from `weather/scenario.py`; the plan and heatmap come back at once, with no keys and no network |
| `GET /api/health`, `/api/schema`, `/api/docs` | health, OpenAPI schema, Swagger UI |

Heatmap: grid points within 25 mi of any route, spacing adapted to keep ≤ 300 points, 49 hourly frames from the departure hour, returned as hour-major integer arrays: `levels` (−1 Unknown), `wind_mph`, `rain_hundredths_in`, `snow_tenths_in` (−1 missing). Scored with the same risk and load rules as checkpoints.

Every error uses one envelope: `{"error": {"code", "message", "details"}}`.

| Code | HTTP |
|---|---|
| `VALIDATION_ERROR` | 400 |
| `NOT_FOUND` (a prepared plan expired) | 404 |
| `NO_ROUTE` | 422 |
| `FORECAST_OUT_OF_RANGE` | 422 |
| `RATE_LIMITED` | 429, with `Retry-After` |
| `UPSTREAM_ERROR` | 502 |
| `UPSTREAM_TIMEOUT` | 504 |
| `INTERNAL_ERROR` (logged; no details leak) | 500 |

### 3.5 Caching, quotas and throttles

| Cache | TTL |
|---|---|
| Prepared plan (by input hash) | 10 min |
| Routes (by origin, destination, departure, weight) | 15 min |
| NWS grid cell for a point / NWS forecast | 1 day / 1 h |
| Place suggestions | 1 h |

Changing the sampling interval re-scores cached routes without calling the routing API again.

**Weather quota per new trip** (1,000 mi, 25 mi interval):

| Item | Calls |
|---|---|
| Checkpoints for 3 routes, after lattice de-duplication (measured: 140) | about 140 |
| Heatmap (measured: 292) | ≤ 300 |
| **Total** | **about 430** |

- Free mode: each user's own 10,000 a day, about 23 new trips per user per day. Repeats cost nothing. Open-Meteo also allows 600 a minute, so two new trips within a minute can hit a 429: the plan then falls back to NWS, and the heatmap retries after `Retry-After`.
- Paid mode (`OPEN_METEO_API_KEY`, 1M calls a month): about 2,400 new trips a month.
- The UI shows the remaining quota from Open-Meteo's `X-RateLimit-Remaining` header.

**Throttles** (per IP): prepare 30 an hour, evaluate and heatmap 60 an hour each, suggest 300 an hour. A daily TomTom ceiling (`TOMTOM_DAILY_LIMIT`, default 1,500 calls, 5 charged per plan) switches routing to OSRM when spent.

**Latency budget:** p50 under 5 s on a cold cache for a 1,000 mi trip; under 300 ms cached. Measured on Chicago → Denver over HTTP: prepare 5.9 s (TomTom 5.4 s of it), evaluate 0.08 s, heatmap prepare 0.11 s and evaluate 0.19 s.

## 4. Frontend

### 4.1 Layout and rules

- **No `.tsx` file exceeds 100 lines** (ESLint `max-lines`, blank lines and comments excluded). Hooks and `.ts` modules are capped at 150.
- Components only render and wire events. Behaviour lives in hooks; pure logic lives in `model/` and `lib/` and is tested without React.
- Map sources, layer specs and icon images are built by plain functions in `features/map/layers/*.ts`; hooks only keep them in sync.
- Only `api/hooks` may import the API client (`no-restricted-imports`). Components never call `fetch`.

```
frontend/src/
  app/          App.tsx, Providers.tsx, ErrorBoundary.tsx, theme, layout/ (panel, drawer, sheet), shortcuts/ (useShortcuts, ShortcutList)
  api/          client.ts, types.ts, errors.ts (ApiError), schema.d.ts (generated by openapi-typescript), hooks/ (useHealth, usePlan, useHeatmap, useSuggest)
  weather/      openMeteoClient.ts: browser POST batches; null on any refusal so the API falls back to NWS; abort
  state/        tripStore.ts (submitted trip, progress), timeStore.ts (slider hour, playing), selectionStore.ts (route, hovered checkpoint)
  design/       tokens.css, riskTokens.ts (the one source of risk colours), heatmapRamps.ts, shields.ts, icons/, basemap.ts (both themes)
  features/
    trip-form/  components/ (TripForm, TripSummary, PlaceInput, DepartureField, LoadField, IntervalField, AdvancedHos, ExampleTrips)
                hooks/ (usePlaceSearch, useTripForm, useSharedTrip, useCopyLink)   model/ (validation.ts, driverHours.ts, examples.ts, tripUrl.ts)
    verdict/    components/ (Verdict, WhyThisRoute, LaterDeparture)   model/ (copy.ts)
    compare/    components/ (RouteComparison, RouteRow, MilesByLevelBar, RouteDetail, RiskStrip, StopList, ScheduleComparison)   model/ (riskRuns.ts, scheduleCopy.ts)
    map/        components/ (MapView, Legend, HeatLegend, CheckpointTooltip)   hooks/ (useMapLibre, useMapLayers, useHeatmapLayer, useTruckLayer)
                layers/ (planData.ts, planLayers.ts, drawIn.ts, icons.ts, heatmap.ts, trucks.ts)
    time-dock/  components/ (TimeDock, HourLabel, LayerToggle, Slider, PlayButton, TimeAxis, StopsRow, HeatmapStatus)   hooks/ (usePlayback)   model/ (timeScale.ts, stopTimeline.ts)
    table/      components/ (CheckpointTable, CheckpointRow)
    status/     components/ (PlanSection, PlanStatus, Notices)   model/ (stateMessages.ts)
  lib/          time.ts, geo.ts, format.ts
```

### 4.2 State

- **Server state** lives in TanStack Query, keyed by trip hash. **UI state** lives in zustand. Neither is copied into the other.
- `timeStore` holds the slider hour. Only the truck, heatmap and playhead layers subscribe to it, through zustand's transient `subscribe` outside React, so scrubbing never re-renders the panel.
- API types are generated from the backend's OpenAPI schema; CI fails if the generated file is stale.

### 4.3 Rendering performance

| Metric | Budget |
|---|---|
| Initial JS (shell, gzip) | ≤ 180 KB; the map and its worker load lazily |
| LCP (desktop) | < 1.8 s |
| CLS | < 0.02 |
| INP | < 100 ms |
| Slider scrub | 60 fps average, p95 frame < 20 ms, 0 network requests, 0 panel re-renders (the last two measured; see below) |
| Plan data → first route paint | < 150 ms (< 200 ms from the response's last byte) |
| Heatmap data → first frame | < 300 ms |
| Lighthouse | Performance ≥ 90, Accessibility 100, Best Practices 100, SEO ≥ 90 |

How:
- Static layers (routes, checkpoints, shields) never rebuild on a slider move: their GeoJSON is built once per plan and shown route (memoised) and pushed with `setData`.
- A theme change reloads the basemap style; the plan layers and icon images are re-added on `style.load` from the last data.
- Heatmap frames are tiny (4 px per grid cell, about 1,200 × 60 px at most), blended between grid points and laid out in Mercator rows. One frame takes about 6 ms (measured over 49 frames on a 77 × 15 grid), so they render on the main thread: the shown hour first, the rest in idle time, each kept once rendered. A Web Worker would add a message protocol to save a few milliseconds once per hour.
- Frames go to MapLibre as `ImageData` through `ImageSource.updateImage`, synchronously; two image layers alternate for a 150 ms crossfade.
- Measured on a live plan: stepping through all 48 hours made 0 network requests and no long tasks; a test with React's `Profiler` fails if the panel re-renders while the slider moves.
- `npm run perf` (Playwright, the machine's GPU) measures every budget above in a real browser and writes `frontend/perf-report.json`: the slider sweep's frame times, requests and panel DOM mutations, the initial JS, and the `route-paint` and `heatmap-frame` User Timing measures the map hooks record. Interaction latency from the Event Timing API stands in for INP. Route paint measured 87–139 ms from the plan's arrival on the map side and 126–179 ms from the response's last byte, over 3 runs of two plans each on an Intel UHD laptop GPU with a fresh browser profile. A CPU profile shows the cost is spread over MapLibre's worker round trip for the route geometry, the first-use compile of the line shaders (about 40 ms, first plan only) and React drawing the panel, so it has no single fix; the budget is set above the measured spread and written down here, not met by a 100 ms target the machine does not reach.
- The plan layers wait for the style (`style.load`), not for MapLibre's `load`: that waits on the basemap tiles too, and never fires if the tile server fails at the wrong moment.
- A new plan's draw-in owns the routes source until it finishes, and its first frame goes out at once, so the map's worker indexes nothing it then throws away.
- Every marker is a GPU symbol layer (a long trip at 10 mi has 840+ checkpoints), drawn from the same shape paths as the panel icons.
- Place search is debounced 200 ms and aborts the previous request. Plan requests are cancelled when the inputs change.
- Fonts are self-hosted and bundled with the stylesheet (`font-display: swap`); tiles use `preconnect`; skeleton and dock heights are fixed.

### 4.4 Design system

**Direction:** "road atlas meets weather radar", built on US highway signage. The map and the time dock carry the visual weight; the panel stays quiet.

- **Type:** Overpass (Highway Gothic lineage), weights 400/600/800, self-hosted woff2, tabular numbers for times and miles. Scale 1.25 on a 16 px base: 28/34, 20/26, 16/24, 14/20, 12/16. Sentence case.
- **Colour tokens:**

| Token | Light | Dark |
|---|---|---|
| `surface` | `#ffffff` | `#1b1f23` |
| `plane` | `#f2f4f5` | `#121518` |
| `ink` | `#1c2126` | `#e8ecef` |
| `ink-2` | `#58626b` | `#9aa4ad` |
| `hairline` | `rgba(28,33,38,.12)` | `rgba(232,236,239,.12)` |
| `accent` (interaction and recommendation only) | `#00684a` | `#3cc48f` |
| `unknown` (with 45° hatch) | `#8a9299` | `#6f777e` |

- **Risk encoding:** the colours people already read as hazard levels: green, amber, orange, red, then near-black (light theme) or near-white (dark theme) for No Travel. Colour is never the only signal, because green and red are the pair colour-blind readers confuse: every level also has its own shape and a text label. `riskTokens.test.ts` checks that every level is at least 3:1 against its theme's surface and that neighbouring levels stay far apart (CIE L*a*b* distance over 25), and that Unknown never reads as Low.

| Level | Light | Dark | Shape | Map line |
|---|---|---|---|---|
| Low | `#1d9a62` | `#3fcf8e` | small circle | thin solid |
| Moderate | `#bd8100` | `#f2bd2c` | diamond | solid |
| High | `#e4521a` | `#ff8a4c` | diamond with "!" | thicker |
| Severe | `#b3202c` | `#ff6b6b` | triangle | thickest |
| No Travel | `#3a0a12` | `#ffe3e3` | octagon | dashed + octagons |
| Unknown | `#8a9299` | `#6f777e` | hollow circle | dotted grey |

- **Rules:**
  - Never colour alone: every risk mark has a shape and a text label.
  - Text is set in `ink`, never in a risk colour.
  - Low is transparent on the heatmap.
  - All values come from `riskTokens.ts` and `tokens.css`; no raw hex or px in components.
  - Forced colours and print fall back to shape and hatch.
- **Not used:** cream backgrounds with a terracotta accent, black with acid green, identical rounded cards with grey shadows, gradient washes, all-caps eyebrow labels, meta strings joined with middle dots, arrows on buttons, monospace data labels, entrance animations on every section.
- **The answer:** the verdict is a highway guide sign: light text on the accent green with the sign's inset border when there is a route to take, light on black when there isn't. On a phone the same sign heads the bottom sheet, so the answer shows without opening it.
- **Layout:** desktop has a 400 px trip panel, a full-bleed map and a time dock under the map (one time axis, the slider, one hours-of-service row per route and a playhead; scrubbing moves the heatmap, the trucks and the playhead together). Routes are compared in aligned rows, not cards. Under 768 px the panel becomes a bottom sheet with three snap points, open to half while the form is, so the first screen shows the form, and down to the verdict once a trip is planned; 768–1023 px uses a drawer, open on load for the same reason.
- **Motion:** one orchestrated moment when a plan arrives (fit, routes draw in, verdict appears); everything else responds to the user. `prefers-reduced-motion` turns it off.
- **Accessibility:** a full keyboard path, slider keys (arrows ±1 h, PageUp/PageDown ±6 h, Home/End, Space), a visible 2 px focus ring, an `aria-live` plan summary, a checkpoint table as the alternative to the map, targets ≥ 44 px (48 on touch), usable at 200 % zoom and 320 px width.

## 5. Domain model

### 5.1 Risk and load rules

The brief's table, read literally:

| | Low | Moderate | High | Severe | No Travel |
|---|---|---|---|---|---|
| Wind (mph) | < 25 | 25 ≤ w < 35 | 35 ≤ w < 45 | 45 ≤ w < 55 | ≥ 55 |
| Rain (in/hr) | < 0.10 | 0.10 ≤ r < 0.25 | 0.25 ≤ r < 0.50 | 0.50 ≤ r ≤ 1.00 | > 1.00 |
| Snow (in/hr) | < 0.5 | 0.5 ≤ s < 1.0 | 1.0 ≤ s < 2.0 | 2.0 ≤ s ≤ 3.0 | > 3.0 |

- A value on a shared edge goes to the higher band, except where the brief writes a strict `>` for No Travel: 1.00 in/hr rain and 3.0 in/hr snow stay Severe.
- **Load rules** apply to wind only, can only raise a level, and are strict (30,000 lb does not trigger; 30,001 lb does):
  - wind ≥ 55 mph → No Travel for any load;
  - 45 ≤ wind < 55 and load > 30,000 lb → No Travel;
  - 35 ≤ wind < 45 and load > 40,000 lb → Severe.
- **Load** is the cargo weight the driver enters, 0–50,000 lb. Routing receives the gross weight (cargo + a 35,000 lb tare) in kg. Cargo over 45,000 lb puts the truck over the 80,000 lb federal gross limit: the app warns and still plans.
- **Checkpoint level** = the worst of load-adjusted wind, rain and snow. The condition that set it is shown as the cause.
- **Inputs:** wind is sustained `wind_speed_10m`; rain is `rain + showers`; snow is `snowfall`.
- **Hour selection:** instantaneous values (wind speed, direction, temperature) use the hour nearest the ETA. Totals and maxima (rain, showers, snowfall, gusts) use the hour ending at or after the ETA, because they describe the preceding hour.
- **Unknown is never Low.** Missing data is grey, excluded from risk miles and the average, and counted as unassessed miles. A known No Travel stays No Travel even if other values are missing.

### 5.2 Sampling and coverage

- Interval of 10, 25 or 50 mi (default 25), the same for all routes. Origin and destination are always checkpoints.
- Each checkpoint covers half the gap before it and half the gap after it, so covered miles add up to the route length exactly.
- Departure: from now − 15 min to now + 5 days, entered in the origin's time zone. Times are UTC internally and shown in the local time of each point.

### 5.3 Ranking

Routes fall into three groups, ranked in this order:
1. **assessed** routes;
2. routes with **insufficient data** (more than 25 % of their miles unassessed), never recommended over an assessed route;
3. **blocked** routes (any No Travel miles), never recommended.

Within each group, in the brief's order:
   1. fewest Severe miles (compared at 0.1 mi);
   2. fewest High miles (0.1 mi);
   3. lowest distance-weighted average risk, Low 0 to No Travel 4 (compared at 0.01);
   4. shortest total trip time, including hours-of-service stops.

- "Why this route" names the first criterion that separated the winner from each alternative, with both values.
- When every route is blocked there is no recommendation: "Do not travel at this departure", plus the earliest departure (and rest plan) that unblocks a route.

### 5.4 Hours of service

All ETAs go through one interface, `Schedule.wallclock_at(mile) -> datetime`. `ContinuousDriving` comes first; `HosSchedule` replaces it without changing the rest of the pipeline, and the comparison view just runs the pipeline with both.

`services/domain/hos.py` simulates the FMCSA property-carrying rules:
- 11 h of driving within a 14 h on-duty window; breaks do not pause the window;
- a 30 min break after 8 h of cumulative driving; on-duty time that isn't driving counts as the break;
- a 10 h off-duty rest resets the 11 h and 14 h clocks;
- the 70 h / 8-day cycle, with a 34 h restart when it runs out;
- a 30 min fuel stop every 1,000 mi, which also counts as the break, and none within 100 mi of the destination (a planning convention, not an FMCSA rule).

Input: the route's time profile, the departure, the driver's starting state (optional: hours driven since the last 10 h rest, hours since the 14 h window opened, cycle hours used; default a fresh driver; no break is assumed since driving began) and the rest plan. Output: a timeline of `DRIVE`, `BREAK_30`, `FUEL`, `REST_10` and `RESTART_34` events with start and end times and miles. Trips under about 8 h of driving are identical to continuous driving.

**The adverse-driving extension (49 CFR §395.1(b)) is never planned for.** It covers conditions that were not known and could not reasonably be known at dispatch, and a forecast checked at dispatch is arguably knowable. This is our reading of the rule, not legal advice.

### 5.5 Rest planning

`services/domain/rest_planner.py` starts from "drive to the legal limit, then rest" and searches for a safer schedule per route:
- each 10 h rest may start up to 6 h earlier (30 min steps) and be extended by 0, 1, 2, 3, 4 or 6 h;
- the departure may be delayed by 1–12 h (1 h steps), only when every route is blocked: the first delay with an unblocked route is offered as "Plan this departure" (the driver's open 14 h window keeps running while they wait; 10 h of waiting is a full rest);
- each candidate re-times the checkpoints against the hourly series already fetched, so it costs no extra API calls;
- the search is greedy, rest by rest, with the remaining rests following the baseline policy;
- a change is accepted only if it is strictly better by the key (ranking key without time, then "not parked in High or worse", then time): strictly safer, or equally safe and not parked in bad weather, or equally so and faster;
- a change never trades known weather for Unknown: a candidate with more Unknown miles than the baseline is rejected, so pushing a checkpoint past the forecast's end can't count as avoiding a storm;
- the weather request runs past the slowest arrival by 12 h plus 12 h per rest (cut at the forecast's end), so every candidate has forecast data;
- levels are memoised per (weather point, forecast hour), so a search costs a few hundred dictionary lookups per schedule.

The output is the schedule, the baseline and the difference, e.g. "Rest stop at mile 412 from Tue, 6:30 PM MST to Wed, 6:30 AM MST: 2 h longer than driving to the limit. Avoids 63 Severe miles, and adds 2 h." Ranking uses the planned schedule; each route also carries summaries for driving to the limit and for continuous driving, shown in "Compare with other schedules".

### 5.6 Advisories

Informational only: they never change a level or the ranking.

| Advisory | Condition |
|---|---|
| Gusts | the gust-implied level is High or worse and higher than the sustained level |
| Crosswind | wind × \|sin(wind direction − road bearing)\| ≥ 35 mph |
| Freezing precipitation | temperature ≤ 32 °F with rain |
| Light trailer | load < 10,000 lb and wind ≥ 35 mph (empty trailers blow over at lower winds than the brief's load rules cover) |
| Low confidence | forecast lead time > 36 h |
| Parked in severe weather | a rest location is High or worse during the rest |

## 6. Decisions

### 6.1 Interpretation of the brief

| Question | Decision |
|---|---|
| Which band owns a shared edge (e.g. wind 35)? | The higher band |
| Rain exactly 1.00 in/hr, snow exactly 3.0 in/hr | Severe: the brief writes `>` for No Travel |
| Load rule at exactly 30,000 / 40,000 lb | Not triggered: the brief writes `>` |
| What is "load weight"? | Cargo; gross = cargo + 35,000 lb tare for routing |
| Gusts or sustained wind? | Sustained for the level; gusts as an advisory |
| Where do No Travel routes rank? | Blocked, last, never recommended |
| Missing weather | Unknown, never Low; > 25 % unassessed is insufficient data |
| "Balancing risk and travel time" | The brief's strict order, plus a 1.6× detour cap instead of a risk tolerance |
| Travel time | Includes legally required stops |
| Which forecast hour? | Nearest hour for instantaneous values; hour ending at or after the ETA for totals |

### 6.2 Technology

| Choice | Over | Why |
|---|---|---|
| TomTom routing | HERE, Mapbox, OSRM only | Truck-aware, free tier without a card; behind an adapter so HERE can drop in |
| Open-Meteo fetched by the browser | Server-side free tier, NWS as primary | Per-IP quota on shared hosting IPs; NWS gives only 6 h precipitation totals |
| Server validates browser weather | Duplicating the rules in TypeScript | One implementation of the rules, tested once |
| MapLibre layers only | Leaflet, MapLibre + deck.gl | GPU line and symbol layers handle 840+ checkpoints; one rendering library, about 300 KB less to load |
| zustand for the slider | React state | Transient subscriptions keep the panel from re-rendering while scrubbing |
| No database | Postgres | Nothing outlives its cache entry |
| No forecast ensembles | GFS ensemble | ×31 quota cost; a lead-time badge shows confidence instead |
| No live truck-stop lookup | Overpass | Rate limits and inconsistent tagging; rests sit at a mile marker near a named town |

## 7. Quality

**Backend** (pytest, hypothesis, respx, time-machine):
- every band edge and load-rule edge from the brief as a named, parametrised test (wind 24.99/25/34.99/35/44.99/45/54.99/55; rain 0.0999/0.10/0.25/0.50/1.00/1.0001; snow 0.49/0.5/1.0/2.0/3.0/3.01; load 30,000/30,001 and 40,000/40,001);
- properties: more wind or load never lowers a level; covered miles sum to the route length; hours-of-service limits are never exceeded;
- hours of service, rest planning, ranking (each criterion deciding in turn), hour selection across time zones and DST, snowfall in inches and centimetres;
- providers against recorded fixtures: de-duplication, detours and the cap, 429 → NWS, timeouts;
- API: every error code, scenarios end to end, the plan cache, a valid OpenAPI schema.
- `services/domain/`: mypy `--strict` and 100 % line + branch coverage; the backend overall ≥ 90 %.

**Frontend** (Vitest, Testing Library, a stubbed `fetch`): form validation, combobox keyboard navigation, every verdict outcome, the slider causing no fetch and no panel re-render, time-zone and DST formatting.

**End to end** (Playwright, `frontend/e2e/`, against the production build and the real API):
- each demo scenario's story, form errors, keyboard shortcuts, shared links, the phone sheet and the tablet drawer, and changing the theme with a plan on the map;
- every state (empty, form errors, suggestions with and without matches, planning, too many trips, planner unreachable, planned, rest stop, everything blocked, fallback notices, map unavailable, heatmap failed) at 1440, 1024, 820 and 390 px in both themes: axe with 0 violations, no sideways scroll, no errors in the page, and a screenshot of each for a look;
- visual regression at 1440×900, 1024×768 and 390×844 in both themes and in forced colours, replaying one recorded plan with the browser clock frozen, since scenario dates move daily;
- the performance sweep written to `perf-report.json`, and Lighthouse CI (`lighthouserc.json`) asserting the §4.3 scores, LCP, CLS and blocking time. These two draw with the GPU: headless Chrome's software WebGL says nothing about a driver's browser. They run locally, not in CI, whose runners have none.

A run plans about 20 new trips against the API's 30 an hour per client, so each run starts a fresh API and the states that only need the wind plan replay the recording.

**CI order:** lint → types → generated API types up to date → architecture rules → unit tests with coverage gates → build → Playwright end-to-end, axe and visual tests → Docker build.

**Security:**
- `DEBUG` off, explicit `ALLOWED_HOSTS` and `SECURE_*` headers in production.
- Settings validated at startup; secrets only from the environment, never logged or returned.
- Throttles and a request size limit.
- Browser-supplied weather is untrusted input: its shape, value ranges and `hourly_units` are validated, and its points must match the ones the server asked for.
