import { describe, expect, it } from "vitest";
import fixture from "../../../../contracts/fixtures/thevenin_contract_fixture.json";
import {
  TheveninCharacteristicPlotData,
  TheveninResponse,
} from "@/api/types";
import { buildNetlistPayload } from "@/features/circuits/components/CircuitNetlistEditor";
import {
  THEVENIN_PRESETS,
  buildTheveninRequest,
} from "@/features/circuits/thevenin/hooks/useTheveninCalculation";

describe("Thevenin Equivalent Request Builder & Contract Fixture", () => {
  it("builds DC load-element and AC phasor requests cleanly", () => {
    const dcReq = buildTheveninRequest(THEVENIN_PRESETS[0].draft);
    expect(dcReq.netlist.mode).toBe("dc");
    expect(dcReq.load_element_id).toBe("RL");
    expect(dcReq.terminal_nodes).toBeUndefined();

    const acReq = buildTheveninRequest(THEVENIN_PRESETS[2].draft);
    expect(acReq.netlist.mode).toBe("ac");
    expect(acReq.netlist.frequency_hz).toBeCloseTo(159.15494309, 5);
    expect(acReq.terminal_nodes).toEqual(["a", "0"]);
  });

  it("parses dependent sources (VCVS/CCVS) and rejects non-numeric inputs", () => {
    const ccvsNet = buildNetlistPayload(THEVENIN_PRESETS[3].draft.netlist);
    expect(ccvsNet.elements[2].ctrl_element_id).toBe("R1");
    expect(ccvsNet.elements[2].gain).toBe(-15);

    expect(() =>
      buildNetlistPayload({
        mode: "ac",
        frequencyHz: "abc",
        elements: THEVENIN_PRESETS[0].draft.netlist.elements,
      })
    ).toThrow(/AC Frequency/);
  });

  it("matches committed thevenin_contract_fixture.json structure", () => {
    const resp = fixture.response as unknown as TheveninResponse;
    expect(resp.status).toBe("success");
    expect(resp.calculator).toBe("circuits.thevenin");
    expect(resp.results.v_th.rect.re).toBeCloseTo(18.0, 6);
    expect(resp.results.z_th?.rect.re).toBeCloseTo(3.0, 6);
    expect(resp.results.norton_current?.rect.re).toBeCloseTo(6.0, 6);
    expect(resp.results.load_analysis?.load_element_id).toBe("RL");

    const plot = resp.plots[0].data as unknown as TheveninCharacteristicPlotData;
    expect(plot.rl_values.length).toBeGreaterThan(10);
    expect(plot.peak_rl_ohm).toBeCloseTo(3.0, 6);
    expect(resp.tables[0].id).toBe("thevenin-parameters");
  });
});
