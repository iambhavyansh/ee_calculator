import { describe, it, expect } from "vitest";
import fixture from "../../../../contracts/fixtures/pole_zero_contract_fixture.json";
import { PoleZeroRequest, PoleZeroResponse, TransferFunctionInput, StateSpaceInput } from "@/api/types";

describe("Pole-Zero Request Builder & Contract Fixture", () => {
  it("builds valid continuous transfer function payload", () => {
    const tf: TransferFunctionInput = {
      type: "tf",
      numerator: [1, 2],
      denominator: [1, 4, 13],
      dt: null,
    };

    const request: PoleZeroRequest = { system: tf };
    expect(request.system.type).toBe("tf");
    expect((request.system as TransferFunctionInput).denominator).toEqual([1, 4, 13]);
  });

  it("builds valid discrete state-space payload", () => {
    const ss: StateSpaceInput = {
      type: "ss",
      A: [[0.5, 0], [0, 0.2]],
      B: [[1], [0]],
      C: [[1, 1]],
      D: [[0]],
      dt: 0.1,
    };

    const request: PoleZeroRequest = { system: ss };
    expect(request.system.type).toBe("ss");
    expect(request.system.dt).toBe(0.1);
  });

  it("matches committed pole_zero_contract_fixture.json structure", () => {
    const response = fixture.response as unknown as PoleZeroResponse;
    expect(response.status).toBe("success");
    expect(response.calculator).toBe("control.pole-zero");
    expect(response.results.stability_status).toBe("stable");
    expect(response.results.num_poles).toBe(2);
    expect(response.results.num_zeros).toBe(1);
    expect(response.plots[0].type).toBe("pole_zero");
    expect(response.tables[0].id).toBe("pole-zero-summary");
    expect(Array.isArray(response.warnings)).toBe(true);
  });
});

