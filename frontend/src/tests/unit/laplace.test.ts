import { describe, it, expect } from "vitest";
import fwdFixture from "../../../../contracts/fixtures/laplace_forward_contract_fixture.json";
import invFixture from "../../../../contracts/fixtures/laplace_inverse_contract_fixture.json";
import { LaplaceResponse, LaplaceWaveformPlotData } from "@/api/types";
import {
  buildLaplaceRequest,
  DEFAULT_LAPLACE_DRAFT,
} from "@/features/signals/laplace/hooks/useLaplaceCalculation";

describe("Laplace Transform Request Builders & Contract Fixtures", () => {
  it("builds forward and inverse Laplace request payloads", () => {
    const fwdReq = buildLaplaceRequest(DEFAULT_LAPLACE_DRAFT);
    expect(fwdReq.operation).toBe("forward");
    expect(fwdReq.input.kind).toBe("expression");

    const invRat = buildLaplaceRequest({
      ...DEFAULT_LAPLACE_DRAFT,
      operation: "inverse",
      invKind: "rational",
      numeratorText: "2, 5",
      denominatorText: "1, 4, 13",
      delay: "1.5",
    });
    expect(invRat.operation).toBe("inverse");
    if (invRat.operation === "inverse" && invRat.input.kind === "rational") {
      expect(invRat.input.numerator).toEqual([2, 5]);
      expect(invRat.input.denominator).toEqual([1, 4, 13]);
      expect(invRat.input.delay).toBe(1.5);
    }
  });

  it("matches committed forward and inverse Laplace contract fixtures", () => {
    const fwd = fwdFixture.response as unknown as LaplaceResponse;
    expect(fwd.status).toBe("success");
    expect(fwd.calculator).toBe("signals.laplace");
    expect(fwd.results.operation).toBe("forward");
    expect(fwd.results.roc?.sigma_min).toBe(-2);
    const fwdPlot = fwd.plots[0].data as unknown as LaplaceWaveformPlotData;
    expect(fwdPlot.t.length).toBe(80);

    const inv = invFixture.response as unknown as LaplaceResponse;
    expect(inv.status).toBe("success");
    expect(inv.results.operation).toBe("inverse");
    expect(inv.results.partial_fraction_latex).toBeTruthy();
    expect(inv.results.poles.length).toBe(2);
    expect(inv.tables[0].id).toBe("poles-zeros");
  });
});

