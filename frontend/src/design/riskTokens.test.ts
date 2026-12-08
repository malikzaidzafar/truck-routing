import { expect, it } from "vitest";

import { installRiskColors, RISK, RISK_ORDER } from "./riskTokens";

function luminance(hex: string): number {
  const channel = (i: number) => {
    const c = parseInt(hex.slice(i, i + 2), 16) / 255;
    return c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
  };
  return 0.2126 * channel(1) + 0.7152 * channel(3) + 0.0722 * channel(5);
}

it("reads as an ordinal ramp: darker with risk in light mode, brighter in dark mode", () => {
  const light = RISK_ORDER.map((level) => luminance(RISK[level].light));
  const dark = RISK_ORDER.map((level) => luminance(RISK[level].dark));
  light.slice(1).forEach((value, i) => expect(value).toBeLessThan(light[i] ?? 0));
  dark.slice(1).forEach((value, i) => expect(value).toBeGreaterThan(dark[i] ?? 0));
});

it("gives CSS a variable per level in each theme", () => {
  const doc = document.implementation.createHTMLDocument();
  installRiskColors(doc);
  const css = doc.head.textContent ?? "";
  expect(css).toContain(":root{--risk-low: #f4a28c;");
  expect(css).toContain(':root[data-theme="dark"]{--risk-low: #93403a;');
  expect(css).toContain("--risk-no-travel: #fac9bd;");
  expect(css).toContain("--risk-unknown: #6f777e;");
});
