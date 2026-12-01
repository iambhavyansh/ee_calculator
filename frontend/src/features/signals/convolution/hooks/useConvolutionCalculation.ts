import { useCallback, useEffect, useMemo, useState } from "react";
import { calculateConvolution } from "@/api/convolution";
import { extractApiErrorMessage, useAsyncJob } from "@/hooks/useAsyncJob";
import {
  ContinuousSignalPreset,
  ConvolutionPlotData,
  ConvolutionRequest,
  ConvolutionResults,
  ResponseEnvelope,
  TableWrapper,
  WarningItem,
} from "@/api/types";

export interface ContinuousSignalFormState {
  kind: "preset" | "expression";
  preset: ContinuousSignalPreset;
  amplitude: string;
  shift: string;
  width: string;
  decay: string;
  frequency: string;
  expression: string;
}

export interface DiscreteSequenceFormState {
  kind: "sequence" | "expression";
  valuesText: string;
  startIndex: string;
  expression: string;
  nStart: string;
  nEnd: string;
}

export interface ConvolutionDraftState {
  mode: "continuous" | "discrete";
  xContinuous: ContinuousSignalFormState;
  hContinuous: ContinuousSignalFormState;
  tStart: string;
  tEnd: string;
  numPoints: string;
  xDiscrete: DiscreteSequenceFormState;
  hDiscrete: DiscreteSequenceFormState;
}

export const DEFAULT_CONVOLUTION_DRAFT: ConvolutionDraftState = {
  mode: "continuous",
  xContinuous: {
    kind: "preset",
    preset: "rect",
    amplitude: "1",
    shift: "0",
    width: "2",
    decay: "1",
    frequency: "1",
    expression: "exp(-t) * u(t)",
  },
  hContinuous: {
    kind: "preset",
    preset: "exp_decay",
    amplitude: "1",
    shift: "0",
    width: "2",
    decay: "1",
    frequency: "1",
    expression: "u(t) - u(t - 2)",
  },
  tStart: "-2",
  tEnd: "8",
  numPoints: "1000",
  xDiscrete: {
    kind: "sequence",
    valuesText: "1, 2, 3, 2, 1",
    startIndex: "0",
    expression: "0.5**n * u(n)",
    nStart: "0",
    nEnd: "8",
  },
  hDiscrete: {
    kind: "sequence",
    valuesText: "1, 1, 1",
    startIndex: "-1",
    expression: "delta(n) + 0.5*delta(n - 2)",
    nStart: "0",
    nEnd: "5",
  },
};

const STORAGE_KEY = "ee_calc.signals.convolution";

function readStoredDraft(): ConvolutionDraftState {
  try {
    const raw = window.localStorage.getItem(`${STORAGE_KEY}:draft`);
    if (!raw) return DEFAULT_CONVOLUTION_DRAFT;
    const parsed = JSON.parse(raw) as Partial<ConvolutionDraftState>;
    return {
      ...DEFAULT_CONVOLUTION_DRAFT,
      ...parsed,
      xContinuous: { ...DEFAULT_CONVOLUTION_DRAFT.xContinuous, ...parsed.xContinuous },
      hContinuous: { ...DEFAULT_CONVOLUTION_DRAFT.hContinuous, ...parsed.hContinuous },
      xDiscrete: { ...DEFAULT_CONVOLUTION_DRAFT.xDiscrete, ...parsed.xDiscrete },
      hDiscrete: { ...DEFAULT_CONVOLUTION_DRAFT.hDiscrete, ...parsed.hDiscrete },
    };
  } catch {
    return DEFAULT_CONVOLUTION_DRAFT;
  }
}

export function parseDiscreteNumberList(text: string): number[] {
  const parts = text
    .split(/[\s,;]+/)
    .map((s) => s.trim())
    .filter(Boolean);
  if (parts.length === 0) {
    throw new Error("Sequence must contain at least one finite number.");
  }
  return parts.map((p) => {
    const num = Number(p);
    if (!Number.isFinite(num)) {
      throw new Error(`Invalid number '${p}' in discrete sequence.`);
    }
    return num;
  });
}

function parseFiniteNum(raw: string, label: string): number {
  const n = Number(raw);
  if (raw.trim() === "" || !Number.isFinite(n)) {
    throw new Error(`${label} must be a valid finite number.`);
  }
  return n;
}

function buildContinuousSignalPayload(sig: ContinuousSignalFormState, label: string) {
  if (sig.kind === "expression") {
    if (!sig.expression.trim()) {
      throw new Error(`${label} expression cannot be empty.`);
    }
    return {
      kind: "expression" as const,
      expression: sig.expression.trim(),
    };
  }

  return {
    kind: "preset" as const,
    preset: sig.preset,
    amplitude: parseFiniteNum(sig.amplitude, `${label} amplitude`),
    shift: parseFiniteNum(sig.shift, `${label} shift`),
    width: parseFiniteNum(sig.width, `${label} width`),
    decay: parseFiniteNum(sig.decay, `${label} decay`),
    frequency: parseFiniteNum(sig.frequency, `${label} frequency`),
  };
}

function buildDiscreteSequencePayload(seq: DiscreteSequenceFormState, label: string) {
  if (seq.kind === "expression") {
    if (!seq.expression.trim()) {
      throw new Error(`${label} expression cannot be empty.`);
    }
    const nStart = Math.trunc(parseFiniteNum(seq.nStart, `${label} n_start`));
    const nEnd = Math.trunc(parseFiniteNum(seq.nEnd, `${label} n_end`));
    return {
      kind: "expression" as const,
      expression: seq.expression.trim(),
      n_start: nStart,
      n_end: nEnd,
    };
  }

  const values = parseDiscreteNumberList(seq.valuesText);
  const startIndex = Math.trunc(parseFiniteNum(seq.startIndex, `${label} start_index`));
  return {
    kind: "sequence" as const,
    values,
    start_index: startIndex,
  };
}

export function buildConvolutionRequest(draft: ConvolutionDraftState): ConvolutionRequest {
  if (draft.mode === "continuous") {
    return {
      mode: "continuous",
      x_signal: buildContinuousSignalPayload(draft.xContinuous, "x(t)"),
      h_signal: buildContinuousSignalPayload(draft.hContinuous, "h(t)"),
      t_start: parseFiniteNum(draft.tStart, "t_start"),
      t_end: parseFiniteNum(draft.tEnd, "t_end"),
      num_points: Math.round(parseFiniteNum(draft.numPoints, "num_points")),
    };
  }

  return {
    mode: "discrete",
    x_sequence: buildDiscreteSequencePayload(draft.xDiscrete, "x[n]"),
    h_sequence: buildDiscreteSequencePayload(draft.hDiscrete, "h[n]"),
  };
}

export function useConvolutionCalculation() {
  const [draft, setDraft] = useState<ConvolutionDraftState>(readStoredDraft);
  const [submitting, setSubmitting] = useState(false);
  const [results, setResults] = useState<ConvolutionResults | null>(null);
  const [plotData, setPlotData] = useState<ConvolutionPlotData | null>(null);
  const [tables, setTables] = useState<TableWrapper[]>([]);
  const [warnings, setWarnings] = useState<WarningItem[]>([]);
  const [generalError, setGeneralError] = useState<string | null>(null);
  const [submittedDraftSnapshot, setSubmittedDraftSnapshot] = useState<string | null>(null);

  const asyncJob = useAsyncJob<ConvolutionResults>({
    storageKey: STORAGE_KEY,
    pollIntervalMs: 2000,
  });

  const applyEnvelope = useCallback((envelope: ResponseEnvelope<ConvolutionResults>) => {
    setResults(envelope.results);
    const convPlot = envelope.plots?.find((p) => p.type === "convolution");
    setPlotData((convPlot?.data as unknown as ConvolutionPlotData) ?? null);
    setTables(envelope.tables ?? []);
    setWarnings(envelope.warnings ?? []);
    setGeneralError(null);
  }, []);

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
    results && submittedDraftSnapshot && submittedDraftSnapshot !== currentSnapshot
  );

  const handleCalculate = useCallback(async () => {
    setGeneralError(null);
    let payload: ConvolutionRequest;
    try {
      payload = buildConvolutionRequest(draft);
    } catch (err) {
      setGeneralError(err instanceof Error ? err.message : "Invalid input parameters.");
      return;
    }

    setSubmitting(true);
    try {
      const response = await calculateConvolution(payload);
      setSubmittedDraftSnapshot(currentSnapshot);

      if (response.status === "accepted") {
        asyncJob.startTrackingJob(response);
      } else {
        asyncJob.stopPolling();
        applyEnvelope(response);
      }
    } catch (err) {
      const parsed = extractApiErrorMessage(err);
      if (parsed.fields && parsed.fields.length > 0) {
        const firstField = parsed.fields[0];
        setGeneralError(`${firstField.path.join(".")}: ${firstField.message}`);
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
      setSubmittedDraftSnapshot(currentSnapshot);
      applyEnvelope(completed);
    }
  }, [applyEnvelope, asyncJob, currentSnapshot]);

  const handleReset = useCallback(() => {
    asyncJob.stopPolling();
    asyncJob.clearSavedJobId();
    setDraft(DEFAULT_CONVOLUTION_DRAFT);
    setResults(null);
    setPlotData(null);
    setTables([]);
    setWarnings([]);
    setGeneralError(null);
    setSubmittedDraftSnapshot(null);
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
