import { describe, it, expect } from "vitest";
import symFixture from "../../../../contracts/fixtures/differential_equation_symbolic_contract_fixture.json";
import numFixture from "../../../../contracts/fixtures/differential_equation_numerical_contract_fixture.json";
import {
  AcceptedJobResponse,
  DifferentialEquationPlotData,
  DifferentialEquationResults,
  DifferentialEquationSyncResponse,
  JobStatusResponse,
} from "@/api/types";
import {
  buildDifferentialEquationRequest,
  DEFAULT_DIFF_EQ_DRAFT,
} from "@/features/signals/differential_equation/hooks/useDifferentialEquationCalculation";

describe("Differential Equation Request Builder & Contract Fixtures", () => {
  it("builds linear symbolic and text numerical ODE requests", () => {
    const symReq = buildDifferentialEquationRequest(DEFAULT_DIFF_EQ_DRAFT);
    expect(symReq.solution_type).toBe("symbolic");
    expect(symReq.ode.kind).toBe("linear");
    if (symReq.ode.kind === "linear") {
      expect(symReq.ode.lhs_coefficients).toEqual([1, 3, 2]);
      expect(symReq.ode.initial_conditions).toEqual([1, 0]);
    }

    const numReq = buildDifferentialEquationRequest({
      ...DEFAULT_DIFF_EQ_DRAFT,
      solutionType: "numerical",
      odeKind: "text",
      textEquation: "y'' + 0.5*y' + sin(y) = cos(t)",
      initialConditionsText: "0.5, 0",
    });
    expect(numReq.solution_type).toBe("numerical");
    expect(numReq.ode.kind).toBe("text");
    if (numReq.ode.kind === "text") {
      expect(numReq.ode.equation).toContain("sin(y)");
      expect(numReq.ode.initial_conditions).toEqual([0.5, 0]);
    }
  });

  it("matches committed symbolic and numerical ODE contract fixtures", () => {
    const sym = symFixture.response as unknown as DifferentialEquationSyncResponse;
    expect(sym.status).toBe("success");
    expect(sym.calculator).toBe("signals.differential-equation");
    expect(sym.results.solution_type_actual).toBe("symbolic");
    expect(sym.results.symbolic_solution).toBeTruthy();
    const symPlot = sym.plots[0].data as unknown as DifferentialEquationPlotData;
    expect(symPlot.t.length).toBe(80);
    expect(sym.tables[0].id).toBe("characteristic-roots");

    const accepted = numFixture.accepted_response as unknown as AcceptedJobResponse;
    expect(accepted.status).toBe("accepted");
    expect(accepted.job_state).toBe("queued");

    const polled = numFixture.job_status_response as unknown as JobStatusResponse<DifferentialEquationResults>;
    expect(polled.job_state).toBe("completed");
    expect(polled.result?.results.solution_type_actual).toBe("numerical");
    expect(polled.result?.plots[0].type).toBe("ode_solution");
  });
});
