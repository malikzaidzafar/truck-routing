"""Record the demo scenarios' routes from OSRM, so scenarios run with no network.

Run from backend/:  uv run python scripts/record_scenarios.py
"""

import json
import os
import sys
from datetime import UTC, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

import django

django.setup()

from services.domain.geo import simplify  # noqa: E402
from services.planning.scenarios import ROUTES_DIR, SCENARIOS  # noqa: E402
from services.planning.trip import TRUCK_TARE_LB  # noqa: E402
from services.routing.alternatives import choose_routes  # noqa: E402
from services.routing.osrm import OsrmRouter  # noqa: E402

# Enough detail that checkpoints land on the road: about 10 m at most off the line.
MAX_POINTS = 4000


def main() -> None:
    ROUTES_DIR.mkdir(exist_ok=True)
    for scenario in SCENARIOS:
        routes = choose_routes(
            OsrmRouter(),
            scenario.origin.point,
            scenario.destination.point,
            departure=datetime.now(UTC),
            gross_weight_lb=scenario.cargo_lb + TRUCK_TARE_LB,
        )
        data = {
            "routes": [
                {
                    "points": [
                        [round(lat, 5), round(lon, 5)]
                        for lat, lon in simplify(list(route.points), MAX_POINTS)
                    ],
                    "miles": [round(m, 3) for m in route.profile.miles],
                    "seconds": [round(s, 1) for s in route.profile.seconds],
                }
                for route in routes
            ]
        }
        path = ROUTES_DIR / f"{scenario.id}.json"
        path.write_text(json.dumps(data, separators=(",", ":")))
        lengths = ", ".join(f"{r.length_mi:.0f} mi" for r in routes)
        print(f"{scenario.id}: {len(routes)} routes ({lengths}), {path.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
