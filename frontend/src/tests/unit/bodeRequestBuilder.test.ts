import { describe, it, expect } from "vitest";
import { BodeRequest, TransferFunctionInput, StateSpaceInput } from "@/api/types";
import { formatComplexNumber } from "@/features/control/components/ComplexNumberView";

describe("Bode Request Builder & Converter Logic", () => {
  it("builds valid continuous transfer function payload for Bode", () => {
    const tf: TransferFunctionInput = {
      type: "tf",
      numerator: [10],
      denominator: [1, 6, 11, 6],
      dt: null,
    };

    const request: BodeRequest = {
      system: tf,
      omega_start: 0.1,
      omega_end: 100,
      num_points: 500,
    };

    expect(request.system.type).toBe("tf");
    expect(request.omega_start).toBe(0.1);
    expect(request.omega_end).toBe(100);
    expect(request.num_points).toBe(500);
  });

  it("builds valid discrete state-space payload for Bode", () => {
    const ss: StateSpaceInput = {
      type: "ss",
      A: [[0.5]],
      B: [[1]],
      C: [[1]],
      D: [[0]],
      dt: 0.05,
    };

    const request: BodeRequest = {
      system: ss,
      num_points: 1000,
    };

    expect(request.system.type).toBe("ss");
    expect(request.system.dt).toBe(0.05);
  });

  it("formats complex numbers in rectangular format", () => {
    expect(formatComplexNumber({ re: -1, im: 0 }, "rect")).toBe("-1.000");
    expect(formatComplexNumber({ re: -1, im: 2 }, "rect")).toBe("-1.000 + 2.000j");
    expect(formatComplexNumber({ re: 0.5, im: -1.5 }, "rect")).toBe("0.500 - 1.500j");
  });

  it("formats complex numbers in polar format (degrees and radians)", () => {
    // 1 + 1j -> r = sqrt(2) ~= 1.414, theta = 45 deg or pi/4 ~= 0.785 rad
    const c = { re: 1, im: 1 };
    expect(formatComplexNumber(c, "polar", "deg")).toBe("1.414 ∠ 45.000°");
    expect(formatComplexNumber(c, "polar", "rad")).toBe("1.414 ∠ 0.785 rad");
  });
});

