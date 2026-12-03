import { describe, it, expect } from "vitest";
import fixture from "../../../../contracts/fixtures/waveform_contract_fixture.json";
import { WaveformPlotData, WaveformResponse } from "@/api/types";
import {
  buildWaveformRequest,
  DEFAULT_WAVEFORM_DRAFT,
} from "@/features/signals/waveform/hooks/useWaveformCalculation";

describe("Waveform Generator Request Builder & Contract Fixture", () => {
  it("builds valid waveform generation requests", () => {
    const sineReq = buildWaveformRequest(DEFAULT_WAVEFORM_DRAFT);
    expect(sineReq.waveform_type).toBe("sine");
    expect(sineReq.amplitude).toBe(5);
    expect(sineReq.frequency_hz).toBe(50);

    const tpReq = buildWaveformRequest({
      ...DEFAULT_WAVEFORM_DRAFT,
      waveformType: "three_phase",
      phaseSequence: "ACB",
      tEnd: "0.04",
    });
    expect(tpReq.waveform_type).toBe("three_phase");
    expect(tpReq.phase_sequence).toBe("ACB");
    expect(tpReq.t_end).toBe(0.04);
  });

  it("matches committed waveform_contract_fixture.json structure", () => {
    const resp = fixture.response as unknown as WaveformResponse;
    expect(resp.status).toBe("success");
    expect(resp.calculator).toBe("signals.waveform");
    expect(resp.results.waveform_type).toBe("three_phase");
    expect(resp.results.line_to_line_rms).toBeGreaterThan(0);
    const plot = resp.plots[0].data as unknown as WaveformPlotData;
    expect(plot.t.length).toBe(120);
    expect(plot.series.length).toBe(3);
    expect(resp.tables[0].rows.length).toBe(3);
  });
});
