/** Colours for the corridor heatmap. Risk uses the risk ramp, with Low left clear so the
 * map shows only what matters; the weather layers use their own hues so they're never
 * mistaken for risk. Weather stops are for display only: risk comes from the API. */
import { RISK, RISK_ORDER, type Theme } from "./riskTokens";

export type RGBA = readonly [number, number, number, number];
export type WeatherLayer = "wind" | "rain" | "snow";

export interface Ramp {
  label: string;
  unit: string;
  /** Ascending [value, colour]; below the first stop is clear. */
  stops: readonly (readonly [number, string])[];
}

const RISK_ALPHA = 0.62;
const UNKNOWN_ALPHA = 0.35;

export function hexToRgba(hex: string, alpha: number): RGBA {
  const channel = (i: number) => parseInt(hex.slice(i, i + 2), 16);
  return [channel(1), channel(3), channel(5), alpha];
}

/** A risk level (0 Low … 4 No Travel, -1 Unknown) as a heatmap colour, or null for clear. */
export function riskColor(level: number, theme: Theme): RGBA | null {
  if (level < 0) return hexToRgba(RISK.unknown[theme], UNKNOWN_ALPHA);
  const key = RISK_ORDER[level];
  return !key || key === "low" ? null : hexToRgba(RISK[key][theme], RISK_ALPHA);
}

export const WEATHER_RAMPS: Record<WeatherLayer, Record<Theme, Ramp>> = {
  wind: {
    light: {
      label: "Wind",
      unit: "mph",
      stops: [
        [15, "#c9c6ef"],
        [30, "#8d86d9"],
        [45, "#5a4fb8"],
        [60, "#2f2580"],
      ],
    },
    dark: {
      label: "Wind",
      unit: "mph",
      stops: [
        [15, "#3a3470"],
        [30, "#5d54b0"],
        [45, "#8f87e0"],
        [60, "#c9c4f7"],
      ],
    },
  },
  rain: {
    light: {
      label: "Rain",
      unit: "in/hr",
      stops: [
        [0.02, "#c4dcef"],
        [0.1, "#7fb1dc"],
        [0.25, "#3b7fbf"],
        [0.5, "#164f8c"],
      ],
    },
    dark: {
      label: "Rain",
      unit: "in/hr",
      stops: [
        [0.02, "#1d3b57"],
        [0.1, "#2f6497"],
        [0.25, "#5c9bd6"],
        [0.5, "#a9cdf0"],
      ],
    },
  },
  snow: {
    light: {
      label: "Snow",
      unit: "in/hr",
      stops: [
        [0.1, "#c6e6e3"],
        [0.5, "#7cc4bd"],
        [1, "#2f8f88"],
        [2, "#105a55"],
      ],
    },
    dark: {
      label: "Snow",
      unit: "in/hr",
      stops: [
        [0.1, "#173f3c"],
        [0.5, "#2a7770"],
        [1, "#55b3aa"],
        [2, "#a8e3dc"],
      ],
    },
  },
};

const WEATHER_ALPHA = 0.6;

/** A weather value on its ramp, interpolated between stops; null below the first. */
export function rampColor(ramp: Ramp, value: number): RGBA | null {
  const { stops } = ramp;
  const first = stops[0];
  if (!first || value < first[0]) return null;
  for (let i = 1; i < stops.length; i++) {
    const [lowValue, lowHex] = stops[i - 1] ?? first;
    const [highValue, highHex] = stops[i] ?? first;
    if (value <= highValue) {
      const t = (value - lowValue) / (highValue - lowValue);
      const a = hexToRgba(lowHex, WEATHER_ALPHA);
      const b = hexToRgba(highHex, WEATHER_ALPHA);
      return [
        a[0] + (b[0] - a[0]) * t,
        a[1] + (b[1] - a[1]) * t,
        a[2] + (b[2] - a[2]) * t,
        WEATHER_ALPHA,
      ];
    }
  }
  return hexToRgba(stops[stops.length - 1]?.[1] ?? first[1], WEATHER_ALPHA);
}
