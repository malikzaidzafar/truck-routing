import { describe, expect, it } from "vitest";

import { settle, step } from "./sheet";

describe("settle", () => {
  it("moves one snap point in the drag direction", () => {
    expect(settle("peek", -120)).toBe("half");
    expect(settle("half", -120)).toBe("full");
    expect(settle("full", 120)).toBe("half");
    expect(settle("half", 120)).toBe("peek");
  });

  it("stays inside the ends", () => {
    expect(settle("full", -300)).toBe("full");
    expect(settle("peek", 300)).toBe("peek");
  });

  it("treats a short drag as a tap that toggles peek and half", () => {
    expect(settle("peek", 10)).toBe("half");
    expect(settle("half", -10)).toBe("peek");
    expect(settle("full", 0)).toBe("peek");
  });
});

it("steps with the keyboard and stops at the ends", () => {
  expect(step("peek", 1)).toBe("half");
  expect(step("full", 1)).toBe("full");
  expect(step("peek", -1)).toBe("peek");
});
