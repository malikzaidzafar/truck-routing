/** Trips that show the app's point in one click. Places as the place search returns them. */
import type { Place } from "../../../api/types";

export interface ExampleTrip {
  name: string;
  origin: Place;
  destination: Place;
  cargoLb: number;
}

const place = (label: string, lat: number, lon: number, timezone: string): Place => ({
  label,
  lat,
  lon,
  timezone,
});

export const EXAMPLE_TRIPS: readonly ExampleTrip[] = [
  {
    name: "Chicago to Denver",
    origin: place("Chicago, IL", 41.8755616, -87.6244212, "America/Chicago"),
    destination: place("Denver, CO", 39.7392364, -104.984862, "America/Denver"),
    cargoLb: 42_000,
  },
  {
    name: "Salt Lake City to Omaha across Wyoming",
    origin: place("Salt Lake City, UT", 40.7596198, -111.886797, "America/Denver"),
    destination: place("Omaha, NE", 41.2587459, -95.9383758, "America/Chicago"),
    cargoLb: 44_000,
  },
  {
    name: "Seattle to Spokane over the Cascades",
    origin: place("Seattle, WA", 47.6038321, -122.330062, "America/Los_Angeles"),
    destination: place("Spokane, WA", 47.6571934, -117.42351, "America/Los_Angeles"),
    cargoLb: 38_000,
  },
];
