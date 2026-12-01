import { describe, it, expect } from "vitest";
import fixture from "../../../../contracts/fixtures/ss_to_tf_contract_fixture.json";
import { StateSpaceInput, StateSpaceToTfRequest, StateSpaceToTfResponse } from "@/api/types";

describe("State Space to Transfer Function Request Builder & Contract Fixture", () => {
  it("builds valid state-space conversion payload", () => {
    const ss: StateSpaceInput = {
      type: "ss",
      A: [[0, 1], [-2, -3]],
      B: [[0], [1]],
      C: [[1, 0]],
      D: [[0]],
      dt: null,
    };

    const request: StateSpaceToTfRequest = { system: ss };
    expect(request.system.type).toBe("ss");
    expect(request.system.A.length).toBe(2);
  });

  it("matches committed ss_to_tf_contract_fixture.json structure", () => {
    const response = fixture.response as unknown as StateSpaceToTfResponse;
    expect(response.status).toBe("success");
    expect(response.calculator).toBe("control.state-space-to-transfer-function");
    expect(response.results.state_order).toBe(2);
    expect(response.results.tf_order).toBe(2);
    expect(response.results.numerator[0]).toBeCloseTo(1.0, 5);
    expect(response.results.denominator[0]).toBeCloseTo(1.0, 5);
    expect(response.results.expression.text).toContain("G(s)");
    expect(response.results.expression.latex).toContain("\\frac");
    expect(response.plots).toEqual([]);
    expect(response.tables).toEqual([]);
  });
});

