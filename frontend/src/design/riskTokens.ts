/** Risk levels as the API names them, with their colours, shapes and labels
 * (ARCHITECTURE.md §4.4). The one source of risk colours, for the map and for CSS. */

export type Theme = "light" | "dark";
export type RiskLevel = "low" | "moderate" | "high" | "severe" | "no_travel";
/** Unknown is never Low: it has its own colour and shape. */
export type RiskKey = RiskLevel | "unknown";

/** Shapes are drawn in a 24 × 24 box. ``mark`` is cut into the fill in the surface colour. */
export interface RiskShapeSpec {
  path: string;
  mark?: string;
  hollow?: boolean;
}

export interface RiskToken {
  label: string;
  light: string;
  dark: string;
  shape: RiskShapeSpec;
}

const CIRCLE = "M12 6a6 6 0 1 1 0 12a6 6 0 1 1 0-12z";
const DIAMOND = "M12 2.5l9.5 9.5-9.5 9.5-9.5-9.5z";

export const RISK: Record<RiskKey, RiskToken> = {
  low: { label: "Low", light: "#1d9a62", dark: "#3fcf8e", shape: { path: CIRCLE } },
  moderate: { label: "Moderate", light: "#bd8100", dark: "#f2bd2c", shape: { path: DIAMOND } },
  high: {
    label: "High",
    light: "#e4521a",
    dark: "#ff8a4c",
    shape: { path: DIAMOND, mark: "M11 7h2v6.5h-2zM11 15h2v2h-2z" },
  },
  severe: {
    label: "Severe",
    light: "#b3202c",
    dark: "#ff6b6b",
    shape: { path: "M12 2.5l10 18H2z" },
  },
  no_travel: {
    label: "No Travel",
    light: "#3a0a12",
    dark: "#ffe3e3",
    shape: { path: "M8.4 3h7.2L21 8.4v7.2L15.6 21H8.4L3 15.6V8.4z" },
  },
  unknown: {
    label: "Unknown",
    light: "#8a9299",
    dark: "#6f777e",
    shape: { path: CIRCLE, hollow: true },
  },
};

/** Lowest to highest; Unknown sits outside the order. */
export const RISK_ORDER: readonly RiskLevel[] = ["low", "moderate", "high", "severe", "no_travel"];

/** Writes ``--risk-low`` … ``--risk-unknown`` for both themes, next to tokens.css. */
export function installRiskColors(doc: Document = document) {
  const vars = (theme: Theme) =>
    Object.entries(RISK)
      .map(([key, token]) => `--risk-${key.replace("_", "-")}: ${token[theme]};`)
      .join("");
  const style = doc.createElement("style");
  style.textContent = `:root{${vars("light")}}:root[data-theme="dark"]{${vars("dark")}}`;
  doc.head.append(style);
}

/** The API's level (0 Low … 4 No Travel, null Unknown) as a token key. */
export function riskKey(level: number | null): RiskKey {
  return level === null ? "unknown" : (RISK_ORDER[level] ?? "unknown");
}
