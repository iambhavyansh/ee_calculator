import { describe, it, expect } from "vitest";
import fixture from "../../../../contracts/fixtures/root_locus_contract_fixture.json";
import {
  RootLocusRequest,
  RootLocusResponse,
  TransferFunctionInput,
  StateSpaceInput,
} from "@/api/types";

describe("Root Locus Request Builder & Contract Fixture", () => {
  it("builds valid continuous transfer function payload", () => {
    const tf: TransferFunctionInput = {
      type: "tf",
      numerator: [1],
      denominator: [1, 6, 11, 6],
      dt: null,
    };

    const request: RootLocusRequest = {
      system: tf,
      gain_start: 0,
      gain_end: 100,
      num_points: 40,
    };

    expect(request.system.type).toBe("tf");
    expect(request.gain_end).toBe(100);
    expect(request.num_points).toBe(40);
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

    const request: RootLocusRequest = { system: ss };
    expect(request.system.type).toBe("ss");
    expect(request.system.dt).toBe(0.1);
  });

  it("matches committed root_locus_contract_fixture.json structure", () => {
    const response = fixture.response as unknown as RootLocusResponse;
    expect(response.status).toBe("success");
    expect(response.calculator).toBe("control.root-locus");
    expect(response.results.num_branches).toBe(3);
    expect(response.results.asymptotes.count).toBe(3);
    expect(response.results.imaginary_axis_crossings.length).toBe(2);
    expect(response.plots[0].type).toBe("root_locus");
    expect(Array.isArray(response.warnings)).toBe(true);
  });
});

