import { describe, it, expect } from "vitest";
import fixture from "../../../../contracts/fixtures/sampling_contract_fixture.json";
import { SamplingComparisonPlotData, SamplingResponse } from "@/api/types";
import {
  buildSamplingRequest,
  DEFAULT_SAMPLING_DRAFT,
} from "@/features/signals/sampling/hooks/useSamplingCalculation";

describe("Sampling Calculator Request Builder & Contract Fixture", () => {
  it("builds multi-tone and expression sampling requests", () => {
    const tonesReq = buildSamplingRequest(DEFAULT_SAMPLING_DRAFT);
    expect(tonesReq.signal.kind).toBe("tones");
    expect(tonesReq.sampling_rate_hz).toBe(300);
    expect(tonesReq.t_end).toBeUndefined();

    const exprReq = buildSamplingRequest({
      ...DEFAULT_SAMPLING_DRAFT,
      signalKind: "expression",
      expression: "sinc(100*t)",
      tEnd: "0.05",
    });
    expect(exprReq.signal.kind).toBe("expression");
    expect(exprReq.t_end).toBe(0.05);
  });

  it("matches committed sampling_contract_fixture.json structure", () => {
    const resp = fixture.response as unknown as SamplingResponse;
    expect(resp.status).toBe("success");
    expect(resp.calculator).toBe("signals.sampling");
    expect(resp.results.nyquist_rate_hz).toBe(240);
    expect(resp.results.rate_status).toBe("adequate");
    const plot = resp.plots[0].data as unknown as SamplingComparisonPlotData;
    expect(plot.t_continuous.length).toBe(120);
    expect(plot.t_sampled.length).toBe(resp.results.num_samples);
    expect(resp.tables[0].id).toBe("sampled-values");
  });
});
