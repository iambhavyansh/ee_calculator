import { describe, it, expect } from "vitest";
import axios, { AxiosError, AxiosHeaders } from "axios";
import continuousFixture from "../../../../contracts/fixtures/convolution_continuous_contract_fixture.json";
import discreteFixture from "../../../../contracts/fixtures/convolution_discrete_contract_fixture.json";
import {
  AcceptedJobResponse,
  ConvolutionPlotData,
  ConvolutionResults,
  ConvolutionSyncResponse,
  JobStatusResponse,
} from "@/api/types";
import {
  buildConvolutionRequest,
  DEFAULT_CONVOLUTION_DRAFT,
  parseDiscreteNumberList,
} from "@/features/signals/convolution/hooks/useConvolutionCalculation";
import { extractApiErrorMessage } from "@/hooks/useAsyncJob";

describe("Convolution Request Builders, Fixtures & Async Error Handling", () => {
  it("parses discrete sequence numbers cleanly and rejects invalid items", () => {
    expect(parseDiscreteNumberList("1, -2.5 3; 4")).toEqual([1, -2.5, 3, 4]);
    expect(() => parseDiscreteNumberList("   ")).toThrow();
    expect(() => parseDiscreteNumberList("1, abc, 3")).toThrow();
  });

  it("builds valid continuous and discrete convolution request payloads", () => {
    const contReq = buildConvolutionRequest(DEFAULT_CONVOLUTION_DRAFT);
    expect(contReq.mode).toBe("continuous");
    if (contReq.mode === "continuous") {
      expect(contReq.x_signal.kind).toBe("preset");
      expect(contReq.t_start).toBe(-2);
      expect(contReq.t_end).toBe(8);
      expect(contReq.num_points).toBe(1000);
    }

    const discReq = buildConvolutionRequest({
      ...DEFAULT_CONVOLUTION_DRAFT,
      mode: "discrete",
      xDiscrete: {
        ...DEFAULT_CONVOLUTION_DRAFT.xDiscrete,
        kind: "expression",
        expression: "0.5**n * u(n)",
        nStart: "0",
        nEnd: "6",
      },
    });
    expect(discReq.mode).toBe("discrete");
    if (discReq.mode === "discrete") {
      expect(discReq.x_sequence.kind).toBe("expression");
      expect(discReq.x_sequence.n_start).toBe(0);
      expect(discReq.x_sequence.n_end).toBe(6);
      expect(discReq.h_sequence.kind).toBe("sequence");
      expect(discReq.h_sequence.start_index).toBe(-1);
    }
  });

  it("matches committed discrete and continuous contract fixtures", () => {
    const discResp = discreteFixture.response as unknown as ConvolutionSyncResponse;
    expect(discResp.status).toBe("success");
    expect(discResp.calculator).toBe("signals.convolution");
    expect(discResp.results.mode).toBe("discrete");
    expect(discResp.results.y_start_index).toBe(-1);
    expect(discResp.plots[0].type).toBe("convolution");
    const discPlot = discResp.plots[0].data as unknown as ConvolutionPlotData;
    expect(discPlot.y_values.length).toBe(discResp.results.y_length);
    expect(discResp.tables.length).toBe(1);

    const accepted = continuousFixture.accepted_response as unknown as AcceptedJobResponse;
    expect(accepted.status).toBe("accepted");
    expect(accepted.calculator).toBe("signals.convolution");
    expect(accepted.job_state).toBe("queued");

    const polled = continuousFixture.job_status_response as unknown as JobStatusResponse<ConvolutionResults>;
    expect(polled.job_state).toBe("completed");
    expect(polled.result?.status).toBe("success");
    expect(polled.result?.plots[0].type).toBe("convolution");
  });

  it("formats 429 QUEUE_FULL Retry-After and 410 JOB_UNAVAILABLE errors", () => {
    const makeAxiosErr = (
      status: number,
      data: unknown,
      headers: Record<string, string> = {}
    ) => {
      const err = new AxiosError("Request failed");
      Object.defineProperty(err, "isAxiosError", { value: true });
      err.response = {
        status,
        statusText: "",
        headers: new AxiosHeaders(headers),
        config: { headers: new AxiosHeaders() },
        data,
      };
      return err;
    };

    expect(axios.isAxiosError(makeAxiosErr(429, {}))).toBe(true);

    const queueFull = extractApiErrorMessage(
      makeAxiosErr(
        429,
        { error: { code: "QUEUE_FULL", message: "The server is busy." } },
        { "retry-after": "10" }
      )
    );
    expect(queueFull.code).toBe("QUEUE_FULL");
    expect(queueFull.retryAfter).toBe("10");
    expect(queueFull.message).toContain("Retry after 10 seconds");

    const gone = extractApiErrorMessage(
      makeAxiosErr(410, {
        error: {
          code: "JOB_UNAVAILABLE",
          message: "This calculation result is no longer available.",
        },
      })
    );
    expect(gone.code).toBe("JOB_UNAVAILABLE");
    expect(gone.message).toContain("no longer available");
  });
});
