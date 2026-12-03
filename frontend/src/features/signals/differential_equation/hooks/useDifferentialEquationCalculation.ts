import { useCallback, useEffect, useMemo, useState } from "react";
import { calculateDifferentialEquation } from "@/api/differentialEquation";
import { extractApiErrorMessage, useAsyncJob } from "@/hooks/useAsyncJob";
import {
  DifferentialEquationPlotData,
  DifferentialEquationRequest,
  DifferentialEquationResults,
  LinearForcingInput,
  OdeSolutionType,
  ResponseEnvelope,
  TableWrapper,
  WarningItem,
} from "@/api/types";
import { parseCoeffList } from "@/features/signals/laplace/hooks/useLaplaceCalculation";

export interface DifferentialEquationDraftState {
  solutionType: OdeSolutionType;
  odeKind: "linear" | "text";
  lhsCoeffsText: string;
  forcingKind: "preset" | "expression";
  forcingPreset: NonNullable<LinearForcingInput["preset"]>;
  forcingAmplitude: string;
  forcingOmega: string;
  forcingDecay: string;
  forcingExpression: string;
  textEquation: string;
  initialConditionsText: string;
  tStart: string;
  tEnd: string;
  numPoints: string;
}

export const DEFAULT_DIFF_EQ_DRAFT: DifferentialEquationDraftState = {
  solutionType: "symbolic",
  odeKind: "linear",
  lhsCoeffsText: "1, 3, 2",
  forcingKind: "expression",
  forcingPreset: "step",
  forcingAmplitude: "1",
  forcingOmega: "2",
  forcingDecay: "1",
  forcingExpression: "exp(-t)",
  textEquation: "y'' + 0.5*y' + sin(y) = cos(t)",
  initialConditionsText: "1, 0",
  tStart: "0",
  tEnd: "",
  numPoints: "500",
};

const STORAGE_KEY = "ee_calc.signals.differential_equation";

function parseFinite(raw: string, label: string): number {
  const num = Number(raw);
  if (raw.trim() === "" || !Number.isFinite(num)) {
    throw new Error(`${label} must be a valid finite number.`);
  }
  return num;
}

function readStoredDraft(): DifferentialEquationDraftState {
  try {
    const raw = window.localStorage.getItem(`${STORAGE_KEY}:draft`);
    if (!raw) return DEFAULT_DIFF_EQ_DRAFT;
    return { ...DEFAULT_DIFF_EQ_DRAFT, ...JSON.parse(raw) };
  } catch {
    return DEFAULT_DIFF_EQ_DRAFT;
  }
}

export function buildDifferentialEquationRequest(
  draft: DifferentialEquationDraftState
): DifferentialEquationRequest {
  const t_start = parseFinite(draft.tStart, "t_start");
  const num_points = Math.round(parseFinite(draft.numPoints, "Points"));
  const t_end = draft.tEnd.trim() ? parseFinite(draft.tEnd, "t_end") : null;
  const ics = draft.initialConditionsText.trim()
    ? parseCoeffList(draft.initialConditionsText, "Initial conditions")
    : undefined;

  if (draft.odeKind === "text") {
    if (!draft.textEquation.trim()) {
      throw new Error("ODE equation cannot be empty.");
    }
    return {
      solution_type: draft.solutionType,
      ode: {
        kind: "text",
        equation: draft.textEquation.trim(),
        ...(ics !== undefined ? { initial_conditions: ics } : {}),
      },
      t_start,
      t_end,
      num_points,
    };
  }

  const lhs_coefficients = parseCoeffList(draft.lhsCoeffsText, "LHS coefficients");
  const forcing: LinearForcingInput =
    draft.forcingKind === "expression"
      ? {
          kind: "expression",
          expression: draft.forcingExpression.trim(),
        }
      : {
          kind: "preset",
          preset: draft.forcingPreset,
          amplitude: parseFinite(draft.forcingAmplitude, "Forcing amplitude"),
          omega: parseFinite(draft.forcingOmega, "Forcing ω"),
          decay: parseFinite(draft.forcingDecay, "Forcing decay a"),
        };

  if (draft.forcingKind === "expression" && !draft.forcingExpression.trim()) {
    throw new Error("Forcing expression cannot be empty.");
  }

  return {
    solution_type: draft.solutionType,
    ode: {
      kind: "linear",
      lhs_coefficients,
      forcing,
      ...(ics !== undefined ? { initial_conditions: ics } : {}),
    },
    t_start,
    t_end,
    num_points,
  };
}

export function useDifferentialEquationCalculation() {
  const [draft, setDraft] = useState<DifferentialEquationDraftState>(readStoredDraft);
  const [submitting, setSubmitting] = useState(false);
  const [results, setResults] = useState<DifferentialEquationResults | null>(null);
  const [plotData, setPlotData] = useState<DifferentialEquationPlotData | null>(null);
  const [tables, setTables] = useState<TableWrapper[]>([]);
  const [warnings, setWarnings] = useState<WarningItem[]>([]);
  const [generalError, setGeneralError] = useState<string | null>(null);
  const [submittedSnapshot, setSubmittedSnapshot] = useState<string | null>(null);

  const asyncJob = useAsyncJob<DifferentialEquationResults>({
    storageKey: STORAGE_KEY,
    pollIntervalMs: 2000,
  });

  const applyEnvelope = useCallback(
    (envelope: ResponseEnvelope<DifferentialEquationResults>) => {
      setResults(envelope.results);
      const odePlot = envelope.plots?.find((p) => p.type === "ode_solution");
      setPlotData((odePlot?.data as unknown as DifferentialEquationPlotData) ?? null);
      setTables(envelope.tables ?? []);
      setWarnings(envelope.warnings ?? []);
      setGeneralError(null);
    },
    []
  );

  useEffect(() => {
    asyncJob.onJobCompleted((envelope) => {
      applyEnvelope(envelope);
    });
  }, [applyEnvelope, asyncJob]);

  useEffect(() => {
    try {
      window.localStorage.setItem(`${STORAGE_KEY}:draft`, JSON.stringify(draft));
    } catch {
      // Ignore storage errors
    }
  }, [draft]);

  const currentSnapshot = useMemo(() => JSON.stringify(draft), [draft]);
  const isStale = Boolean(
    results && submittedSnapshot && submittedSnapshot !== currentSnapshot
  );

  const handleCalculate = useCallback(async () => {
    setGeneralError(null);
    let payload: DifferentialEquationRequest;
    try {
      payload = buildDifferentialEquationRequest(draft);
    } catch (err) {
      setGeneralError(err instanceof Error ? err.message : "Invalid inputs.");
      return;
    }

    setSubmitting(true);
    try {
      const response = await calculateDifferentialEquation(payload);
      setSubmittedSnapshot(currentSnapshot);

      if (response.status === "accepted") {
        asyncJob.startTrackingJob(response);
      } else {
        asyncJob.stopPolling();
        applyEnvelope(response);
      }
    } catch (err) {
      const parsed = extractApiErrorMessage(err);
      if (parsed.fields && parsed.fields.length > 0) {
        const first = parsed.fields[0];
        setGeneralError(`${first.path.join(".")}: ${first.message}`);
      } else {
        setGeneralError(parsed.message);
      }
    } finally {
      setSubmitting(false);
    }
  }, [applyEnvelope, asyncJob, currentSnapshot, draft]);

  const handleCheckPreviousJob = useCallback(async () => {
    setGeneralError(null);
    const completed = await asyncJob.checkPreviousJob();
    if (completed) {
      setSubmittedSnapshot(currentSnapshot);
      applyEnvelope(completed);
    }
  }, [applyEnvelope, asyncJob, currentSnapshot]);

  const handleReset = useCallback(() => {
    asyncJob.stopPolling();
    asyncJob.clearSavedJobId();
    setDraft(DEFAULT_DIFF_EQ_DRAFT);
    setResults(null);
    setPlotData(null);
    setTables([]);
    setWarnings([]);
    setGeneralError(null);
    setSubmittedSnapshot(null);
  }, [asyncJob]);

  return {
    draft,
    setDraft,
    submitting,
    results,
    plotData,
    tables,
    warnings,
    generalError: generalError || asyncJob.jobError,
    isStale,
    jobState: asyncJob.jobState,
    isPolling: asyncJob.isPolling,
    previousJobId: asyncJob.previousJobId,
    transientNotice: asyncJob.transientNotice,
    handleCalculate,
    handleCheckPreviousJob,
    handleReset,
  };
}
