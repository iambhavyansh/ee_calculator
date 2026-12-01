import { useCallback, useEffect, useState } from "react";
import { calculateLaplace } from "@/api/laplace";
import { extractApiErrorMessage } from "@/hooks/useAsyncJob";
import {
  LaplaceForwardPreset,
  LaplaceOperation,
  LaplaceRequest,
  LaplaceResults,
  LaplaceWaveformPlotData,
  TableWrapper,
  WarningItem,
} from "@/api/types";

export interface LaplaceDraftState {
  operation: LaplaceOperation;
  fwdKind: "expression" | "preset";
  fwdExpression: string;
  fwdPreset: LaplaceForwardPreset;
  amplitude: string;
  decay: string;
  omega: string;
  shift: string;
  invKind: "expression" | "rational";
  invExpression: string;
  numeratorText: string;
  denominatorText: string;
  delay: string;
  tStart: string;
  tEnd: string;
  numPoints: string;
}

export const DEFAULT_LAPLACE_DRAFT: LaplaceDraftState = {
  operation: "forward",
  fwdKind: "expression",
  fwdExpression: "exp(-2*t) * cos(4*t) * u(t)",
  fwdPreset: "damped_cosine",
  amplitude: "1",
  decay: "2",
  omega: "4",
  shift: "0",
  invKind: "expression",
  invExpression: "(2*s + 5) / (s**2 + 4*s + 13)",
  numeratorText: "2, 5",
  denominatorText: "1, 4, 13",
  delay: "0",
  tStart: "0",
  tEnd: "5",
  numPoints: "400",
};

const STORAGE_KEY = "ee_calc.signals.laplace:draft";

function parseFinite(raw: string, label: string): number {
  const num = Number(raw);
  if (raw.trim() === "" || !Number.isFinite(num)) {
    throw new Error(`${label} must be a valid finite number.`);
  }
  return num;
}

export function parseCoeffList(raw: string, label: string): number[] {
  const parts = raw
    .split(/[\s,;]+/)
    .map((s) => s.trim())
    .filter(Boolean);
  if (parts.length === 0) {
    throw new Error(`${label} cannot be empty.`);
  }
  return parts.map((p) => {
    const val = Number(p);
    if (!Number.isFinite(val)) {
      throw new Error(`Invalid coefficient '${p}' in ${label}.`);
    }
    return val;
  });
}

function readStoredDraft(): LaplaceDraftState {
  try {
    const raw = window.localStorage.getItem(STORAGE_KEY);
    if (!raw) return DEFAULT_LAPLACE_DRAFT;
    return { ...DEFAULT_LAPLACE_DRAFT, ...JSON.parse(raw) };
  } catch {
    return DEFAULT_LAPLACE_DRAFT;
  }
}

export function buildLaplaceRequest(draft: LaplaceDraftState): LaplaceRequest {
  const t_start = parseFinite(draft.tStart, "t_start");
  const t_end = parseFinite(draft.tEnd, "t_end");
  const num_points = Math.round(parseFinite(draft.numPoints, "Plot points"));

  if (draft.operation === "forward") {
    if (draft.fwdKind === "expression") {
      if (!draft.fwdExpression.trim()) {
        throw new Error("Time-domain expression x(t) cannot be empty.");
      }
      return {
        operation: "forward",
        input: {
          kind: "expression",
          expression: draft.fwdExpression.trim(),
        },
        t_start,
        t_end,
        num_points,
      };
    }

    return {
      operation: "forward",
      input: {
        kind: "preset",
        preset: draft.fwdPreset,
        amplitude: parseFinite(draft.amplitude, "Amplitude"),
        decay: parseFinite(draft.decay, "Decay rate a"),
        omega: parseFinite(draft.omega, "Frequency ω"),
        shift: parseFinite(draft.shift, "Shift t₀"),
      },
      t_start,
      t_end,
      num_points,
    };
  }

  if (draft.invKind === "expression") {
    if (!draft.invExpression.trim()) {
      throw new Error("s-domain expression X(s) cannot be empty.");
    }
    return {
      operation: "inverse",
      input: {
        kind: "expression",
        expression: draft.invExpression.trim(),
      },
      t_start,
      t_end,
      num_points,
    };
  }

  return {
    operation: "inverse",
    input: {
      kind: "rational",
      numerator: parseCoeffList(draft.numeratorText, "Numerator"),
      denominator: parseCoeffList(draft.denominatorText, "Denominator"),
      delay: parseFinite(draft.delay, "Delay τ"),
    },
    t_start,
    t_end,
    num_points,
  };
}

export function useLaplaceCalculation() {
  const [draft, setDraft] = useState<LaplaceDraftState>(readStoredDraft);
  const [loading, setLoading] = useState(false);
  const [results, setResults] = useState<LaplaceResults | null>(null);
  const [plotData, setPlotData] = useState<LaplaceWaveformPlotData | null>(null);
  const [tables, setTables] = useState<TableWrapper[]>([]);
  const [warnings, setWarnings] = useState<WarningItem[]>([]);
  const [generalError, setGeneralError] = useState<string | null>(null);

  useEffect(() => {
    try {
      window.localStorage.setItem(STORAGE_KEY, JSON.stringify(draft));
    } catch {
      // Ignore storage errors
    }
  }, [draft]);

  const handleCalculate = useCallback(async () => {
    setGeneralError(null);
    let payload: LaplaceRequest;
    try {
      payload = buildLaplaceRequest(draft);
    } catch (err) {
      setGeneralError(err instanceof Error ? err.message : "Invalid inputs.");
      return;
    }

    setLoading(true);
    try {
      const response = await calculateLaplace(payload);
      setResults(response.results);
      const wf = response.plots.find((p) => p.type === "laplace_waveform");
      setPlotData((wf?.data as unknown as LaplaceWaveformPlotData) ?? null);
      setTables(response.tables ?? []);
      setWarnings(response.warnings ?? []);
    } catch (err) {
      const parsed = extractApiErrorMessage(err);
      if (parsed.fields && parsed.fields.length > 0) {
        const first = parsed.fields[0];
        setGeneralError(`${first.path.join(".")}: ${first.message}`);
      } else {
        setGeneralError(parsed.message);
      }
    } finally {
      setLoading(false);
    }
  }, [draft]);

  const handleReset = useCallback(() => {
    setDraft(DEFAULT_LAPLACE_DRAFT);
    setResults(null);
    setPlotData(null);
    setTables([]);
    setWarnings([]);
    setGeneralError(null);
  }, []);

  return {
    draft,
    setDraft,
    loading,
    results,
    plotData,
    tables,
    warnings,
    generalError,
    handleCalculate,
    handleReset,
  };
}

