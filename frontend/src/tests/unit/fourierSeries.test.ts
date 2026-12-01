import { describe, it, expect } from "vitest";
import fixture from "../../../../contracts/fixtures/fourier_series_contract_fixture.json";
import {
  FourierReconstructionPlotData,
  FourierSeriesResponse,
  FourierSpectrumPlotData,
} from "@/api/types";
import {
  buildFourierSeriesRequest,
  DEFAULT_FOURIER_DRAFT,
} from "@/features/signals/fourier_series/hooks/useFourierSeriesCalculation";

describe("Fourier Series Request Builder & Contract Fixture", () => {
  it("builds piecewise and preset Fourier Series requests cleanly", () => {
    const piecewiseReq = buildFourierSeriesRequest(DEFAULT_FOURIER_DRAFT);
    expect(piecewiseReq.input.type).toBe("piecewise");
    expect(piecewiseReq.num_harmonics).toBe(10);
    if (piecewiseReq.input.type === "piecewise") {
      expect(piecewiseReq.input.period).toBe(2);
      expect(piecewiseReq.input.segments.length).toBe(2);
    }

    const presetReq = buildFourierSeriesRequest({
      ...DEFAULT_FOURIER_DRAFT,
      inputType: "preset",
      preset: "sawtooth",
      period: "4",
      amplitude: "3",
      numHarmonics: "15",
    });
    expect(presetReq.input.type).toBe("preset");
    expect(presetReq.num_harmonics).toBe(15);
    if (presetReq.input.type === "preset") {
      expect(presetReq.input.preset).toBe("sawtooth");
      expect(presetReq.input.amplitude).toBe(3);
    }
  });

  it("rejects empty piecewise expressions", () => {
    expect(() =>
      buildFourierSeriesRequest({
        ...DEFAULT_FOURIER_DRAFT,
        segments: [{ start: "0", end: "1", expression: "   " }],
      })
    ).toThrow();
  });

  it("matches committed fourier_series_contract_fixture.json structure", () => {
    const response = fixture.response as unknown as FourierSeriesResponse;
    expect(response.status).toBe("success");
    expect(response.calculator).toBe("signals.fourier-series");
    expect(response.results.num_harmonics).toBe(5);
    expect(response.results.an.length).toBe(5);
    expect(response.results.bn.length).toBe(5);
    expect(response.plots.length).toBe(2);

    const recon = response.plots[0].data as unknown as FourierReconstructionPlotData;
    const spec = response.plots[1].data as unknown as FourierSpectrumPlotData;
    expect(recon.t.length).toBe(120);
    expect(recon.reconstructed.length).toBe(120);
    expect(spec.n.length).toBe(6);
    expect(response.tables[0].rows.length).toBe(6);
  });
});

