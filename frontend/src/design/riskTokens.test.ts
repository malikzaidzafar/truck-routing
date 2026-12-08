import { expect, it } from "vitest";

import { installRiskColors, RISK, RISK_ORDER, type Theme } from "./riskTokens";

const SURFACE: Record<Theme, string> = { light: "#ffffff", dark: "#1b1f23" };

const channels = (hex: string) => [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16) / 255);
const linear = (c: number) => (c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4);

function luminance(hex: string): number {
  const [r = 0, g = 0, b = 0] = channels(hex).map(linear);
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}

function contrast(a: string, b: string): number {
  const [high = 0, low = 0] = [luminance(a), luminance(b)].sort((x, y) => y - x);
  return (high + 0.05) / (low + 0.05);
}

/** CIE L*a*b*, to measure how far apart two colours look. */
function lab(hex: string): number[] {
  const [r = 0, g = 0, b = 0] = channels(hex).map(linear);
  const xyz = [
    (0.4124 * r + 0.3576 * g + 0.1805 * b) / 0.95047,
    0.2126 * r + 0.7152 * g + 0.0722 * b,
    (0.0193 * r + 0.1192 * g + 0.9505 * b) / 1.08883,
  ].map((t) => (t > 0.008856 ? Math.cbrt(t) : 7.787 * t + 16 / 116));
  const [x = 0, y = 0, z = 0] = xyz;
  return [116 * y - 16, 500 * (x - y), 200 * (y - z)];
}

const distance = (a: string, b: string) =>
  Math.hypot(...lab(a).map((v, i) => v - (lab(b)[i] ?? 0)));

it.each(["light", "dark"] as const)("keeps every level visible on the %s surface", (theme) => {
  for (const level of [...RISK_ORDER, "unknown"] as const)
    expect(contrast(RISK[level][theme], SURFACE[theme])).toBeGreaterThanOrEqual(3);
});

it.each(["light", "dark"] as const)("keeps neighbouring levels apart in the %s theme", (theme) => {
  RISK_ORDER.slice(1).forEach((level, i) => {
    const before = RISK_ORDER[i] ?? "low";
    expect(distance(RISK[before][theme], RISK[level][theme])).toBeGreaterThan(25);
  });
});

it("never lets Unknown pass for Low", () => {
  for (const theme of ["light", "dark"] as const)
    expect(distance(RISK.unknown[theme], RISK.low[theme])).toBeGreaterThan(25);
});

it("gives CSS a variable per level in each theme", () => {
  const doc = document.implementation.createHTMLDocument();
  installRiskColors(doc);
  const css = doc.head.textContent ?? "";
  expect(css).toContain(":root{--risk-low: #1d9a62;");
  expect(css).toContain(':root[data-theme="dark"]{--risk-low: #3fcf8e;');
  expect(css).toContain("--risk-no-travel: #ffe3e3;");
  expect(css).toContain("--risk-unknown: #6f777e;");
});
