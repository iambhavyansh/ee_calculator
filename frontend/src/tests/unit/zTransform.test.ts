import { describe, it, expect } from "vitest";
import fwdFixture from "../../../../contracts/fixtures/z_transform_forward_contract_fixture.json";
import invFixture from "../../../../contracts/fixtures/z_transform_inverse_contract_fixture.json";
import {
  ZPoleZeroPlotData,
  ZSequencePlotData,
  ZTransformResponse,
} from "@/api/types";
import {
  buildZTransformRequest,
  DEFAULT_Z_DRAFT,
} from "@/features/signals/z_transform/hooks/useZTransformCalculation";

describe("Z-Transform Request Builders & Contract Fixtures", () => {
  it("builds forward and inverse Z-transform request payloads", () => {
    const fwdReq = buildZTransformRequest(DEFAULT_Z_DRAFT);
    expect(fwdReq.operation).toBe("forward");
    expect(fwdReq.n_end).toBe(20);
    expect(fwdReq.input.kind).toBe("expression");

    const invReq = buildZTransformRequest({
      ...DEFAULT_Z_DRAFT,
      operation: "inverse",
      invKind: "rational",
      numeratorText: "1, -0.5",
      denominatorText: "1, -1.2, 0.5",
      convention: "z_inv",
      nEnd: "25",
    });
    expect(invReq.operation).toBe("inverse");
    if (invReq.operation === "inverse" && invReq.input.kind === "rational") {
      expect(invReq.input.numerator).toEqual([1, -0.5]);
      expect(invReq.input.denominator).toEqual([1, -1.2, 0.5]);
      expect(invReq.input.convention).toBe("z_inv");
    }
  });

  it("matches committed forward and inverse Z-transform contract fixtures", () => {
    const fwd = fwdFixture.response as unknown as ZTransformResponse;
    expect(fwd.status).toBe("success");
    expect(fwd.calculator).toBe("signals.z-transform");
    expect(fwd.results.operation).toBe("forward");
    expect(fwd.results.is_bibo_stable).toBe(true);
    const seqData = fwd.plots[0].data as unknown as ZSequencePlotData;
    const pzData = fwd.plots[1].data as unknown as ZPoleZeroPlotData;
    expect(seqData.n.length).toBe(16);
    expect(pzData.poles.length).toBe(2);

    const inv = invFixture.response as unknown as ZTransformResponse;
    expect(inv.status).toBe("success");
    expect(inv.results.operation).toBe("inverse");
    expect(inv.results.output_expression).toBeTruthy();
    expect(inv.tables[0].id).toBe("z-samples");
  });
});
