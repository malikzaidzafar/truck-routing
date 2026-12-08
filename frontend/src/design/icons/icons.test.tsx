import { render, screen } from "@testing-library/react";
import { expect, it } from "vitest";

import { RiskShape } from "./RiskShape";
import { RouteShield } from "./RouteShield";

it("hides the route shield from screen readers, which read the words beside it", () => {
  render(
    <h2>
      <RouteShield routeId="A" recommended />
      Take Route A
    </h2>,
  );
  expect(screen.getByRole("heading")).toHaveAccessibleName("Take Route A");
});

it("draws Unknown hollow, so it never reads as a filled Low", () => {
  const { container } = render(
    <>
      <RiskShape level="unknown" />
      <RiskShape level="low" />
    </>,
  );
  const [unknown, low] = container.querySelectorAll("path");
  expect(unknown).toHaveAttribute("fill", "none");
  expect(low).toHaveAttribute("fill", "var(--risk-low)");
});

it("cuts the High mark into its diamond", () => {
  const { container } = render(<RiskShape level="high" />);
  expect(container.querySelectorAll("path")).toHaveLength(2);
});
