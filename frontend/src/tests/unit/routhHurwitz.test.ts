import { describe, it, expect } from "vitest";
import fixture from "../../../../contracts/fixtures/routh_hurwitz_contract_fixture.json";
import {
  RouthHurwitzRequest,
  RouthHurwitzResponse,
  TransferFunctionInput,
  StateSpaceInput,
} from "@/api/types";

describe("Routh-Hurwitz Request Builder & Contract Fixture", () => {
  it("builds valid continuous transfer function payload", () => {
    const tf: TransferFunctionInput = {
      type: "tf",
      numerator: [1],
      denominator: [1, 2, 3, 6],
      dt: null,
    };

    const request: RouthHurwitzRequest = {
      system: tf,
      characteristic_target: "denominator",
    };

    expect(request.system.type).toBe("tf");
    expect(request.characteristic_target).toBe("denominator");
  });

  it("builds valid closed-loop state-space payload", () => {
    const ss: StateSpaceInput = {
      type: "ss",
      A: [[0, 1], [-2, -3]],
      B: [[0], [1]],
      C: [[1, 0]],
      D: [[0]],
      dt: null,
    };

    const request: RouthHurwitzRequest = {
      system: ss,
      characteristic_target: "closed_loop",
    };

    expect(request.system.type).toBe("ss");
    expect(request.characteristic_target).toBe("closed_loop");
  });

  it("matches committed routh_hurwitz_contract_fixture.json structure", () => {
    const response = fixture.response as unknown as RouthHurwitzResponse;
    expect(response.status).toBe("success");
    expect(response.calculator).toBe("control.routh-hurwitz");
    expect(response.results.stability_status).toBe("marginally_stable");
    expect(response.results.special_cases).toContain("row_of_zeros");
    expect(response.plots).toEqual([]);
    expect(response.tables[0].id).toBe("routh-array");
    expect(response.tables[0].rows.length).toBe(4);
  });
});

