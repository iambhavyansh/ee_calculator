import { describe, it, expect } from "vitest";
import fixture from "../../../../contracts/fixtures/time_domain_contract_fixture.json";
import {
  StateSpaceInput,
  TimeDomainRequest,
  TimeDomainResponse,
  TransferFunctionInput,
} from "@/api/types";

describe("Time-Domain Request Builder & Contract Fixture", () => {
  it("builds valid continuous step transfer-function payload", () => {
    const tf: TransferFunctionInput = {
      type: "tf",
      numerator: [25],
      denominator: [1, 4, 25],
      dt: null,
    };

    const request: TimeDomainRequest = {
      system: tf,
      loop_mode: "open_loop",
      input_signal: { type: "step", amplitude: 1 },
      t_start: 0,
      t_end: 4,
      num_points: 50,
    };

    expect(request.system.type).toBe("tf");
    expect(request.input_signal.type).toBe("step");
  });

  it("builds valid state-space payload with initial state and expression", () => {
    const ss: StateSpaceInput = {
      type: "ss",
      A: [[-2]],
      B: [[1]],
      C: [[1]],
      D: [[0]],
      dt: null,
    };

    const request: TimeDomainRequest = {
      system: ss,
      input_signal: { type: "expression", expression: "sin(2*pi*t)" },
      initial_state: [1.5],
    };

    expect(request.initial_state).toEqual([1.5]);
    expect(request.input_signal.type).toBe("expression");
  });

  it("matches committed time_domain_contract_fixture.json structure", () => {
    const response = fixture.response as unknown as TimeDomainResponse;
    expect(response.status).toBe("success");
    expect(response.calculator).toBe("control.time-domain");
    expect(response.results.is_stable).toBe(true);
    expect(response.results.metrics.overshoot_pct).toBeGreaterThan(20);
    expect(response.plots[0].type).toBe("time_response");
    expect(response.tables).toEqual([]);
  });
});

