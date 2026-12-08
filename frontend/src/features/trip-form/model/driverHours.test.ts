import { describe, expect, it } from "vitest";

import { FRESH_VALUES, validateDriver } from "./driverHours";

const hours = (drivenH: string, onDutyH: string, cycleH: string) =>
  validateDriver({ drivenH, onDutyH, cycleH });

describe("driver hours", () => {
  it("leaves the driver fresh when every box is blank", () => {
    expect(validateDriver(FRESH_VALUES)).toEqual({ driver: null });
  });

  it("fills blank boxes with the smallest value that fits", () => {
    expect(hours("5", "", "").driver).toEqual({ driven_h: 5, on_duty_h: 5, cycle_h: 5 });
    expect(hours("", "6", "").driver).toEqual({ driven_h: 0, on_duty_h: 6, cycle_h: 6 });
    expect(hours("", "", "40").driver).toEqual({ driven_h: 0, on_duty_h: 0, cycle_h: 40 });
  });

  it("allows every limit exactly", () => {
    expect(hours("11", "14", "70").driver).toEqual({ driven_h: 11, on_duty_h: 14, cycle_h: 70 });
  });

  it.each([
    ["11.5", "", "", "Enter hours driven from 0 to 11."],
    ["", "-1", "", "Enter hours on duty from 0 to 14."],
    ["", "", "71", "Enter cycle hours from 0 to 70."],
    ["abc", "", "", "Enter hours driven from 0 to 11."],
    ["6", "5", "", "Hours on duty include the hours driven."],
    ["", "8", "6", "Cycle hours include today's hours on duty."],
  ])("refuses %s / %s / %s", (driven, onDuty, cycle, error) => {
    expect(hours(driven, onDuty, cycle)).toEqual({ error, driver: null });
  });
});
