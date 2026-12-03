import { useCallback, useEffect, useState } from "react";
import { calculateZTransform } from "@/api/zTransform";
import { extractApiErrorMessage } from "@/hooks/useAsyncJob";
import {
  TableWrapper,
  WarningItem,
  ZForwardPreset,
  ZOperation,
  ZPoleZeroPlotData,
  ZSequencePlotData,
  ZTransformRequest,
  ZTransformResults,
} from "@/api/types";
import { parseDiscreteNumberList } from "@/features/signals/convolution/hooks/useConvolutionCalculation";
import { parseCoeffList } from "@/features/signals/laplace/hooks/useLaplaceCalculation";

export interface ZTransformDraftState {
  operation: ZOperation;
  fwdKind: "expression" | "preset" | "sequence";
  fwdExpression: string;
  fwdPreset: ZForwardPreset;
  amplitude: string;
  base: string;
  omega: string;
  shift: string;
  sequenceValuesText: string;
  sequenceStartIndex: string;
  invKind: "expression" | "rational";
  invExpression: string;
  numeratorText: string;
  denominatorText: string;
  convention: "z_inv" | "z";
  nEnd: string;
}

export const DEFAULT_Z_DRAFT: ZTransformDraftState = {
  operation: "forward",
  fwdKind: "expression",
  fwdExpression: "(0.5)**n * cos(pi*n/3) * u(n)",
  fwdPreset: "damped_cosine",
  amplitude: "1",
  base: "0.5",
  omega: "1.0472",
  shift: "0",
  sequenceValuesText: "1, -0.5, 0.25, 0.125",
  sequenceStartIndex: "0",
  invKind: "rational",
  invExpression: "z * (z - 0.5) / (z**2 - 1.2*z + 0.5)",
  numeratorText: "1, -0.5",
  denominatorText: "1, -1.2, 0.5",
  convention: "z_inv",
  nEnd: "20",
};

const STORAGE_KEY = "ee_calc.signals.z_transform:draft";

function parseFinite(raw: string, label: string): number {
  const num = Number(raw);
  if (raw.trim() === "" || !Number.isFinite(num)) {
    throw new Error(`${label} must be a valid finite number.`);
  }
  return num;
}

function readStoredDraft(): ZTransformDraftState {
  try {
    const raw = window.localStorage.getItem(STORAGE_KEY);
    if (!raw) return DEFAULT_Z_DRAFT;
    return { ...DEFAULT_Z_DRAFT, ...JSON.parse(raw) };
  } catch {
    return DEFAULT_Z_DRAFT;
  }
}

export function buildZTransformRequest(draft: ZTransformDraftState): ZTransformRequest {
  const n_end = Math.round(parseFinite(draft.nEnd, "Sample horizon n_end"));

  if (draft.operation === "forward") {
    if (draft.fwdKind === "expression") {
      if (!draft.fwdExpression.trim()) {
        throw new Error("Discrete-time expression x[n] cannot be empty.");
      }
      return {
        operation: "forward",
        input: { kind: "expression", expression: draft.fwdExpression.trim() },
        n_end,
      };
    }

    if (draft.fwdKind === "preset") {
      return {
        operation: "forward",
        input: {
          kind: "preset",
          preset: draft.fwdPreset,
          amplitude: parseFinite(draft.amplitude, "Amplitude"),
          base: parseFinite(draft.base, "Base a"),
          omega: parseFinite(draft.omega, "Frequency ω₀"),
          shift: Math.trunc(parseFinite(draft.shift, "Shift n₀")),
        },
        n_end,
      };
    }

    return {
      operation: "forward",
      input: {
        kind: "sequence",
        values: parseDiscreteNumberList(draft.sequenceValuesText),
        start_index: Math.trunc(parseFinite(draft.sequenceStartIndex, "Start index n₀")),
      },
      n_end,
    };
  }

  if (draft.invKind === "expression") {
    if (!draft.invExpression.trim()) {
      throw new Error("z-domain expression X(z) cannot be empty.");
    }
    return {
      operation: "inverse",
      input: { kind: "expression", expression: draft.invExpression.trim() },
      n_end,
    };
  }

  return {
    operation: "inverse",
    input: {
      kind: "rational",
      numerator: parseCoeffList(draft.numeratorText, "Numerator"),
      denominator: parseCoeffList(draft.denominatorText, "Denominator"),
      convention: draft.convention,
    },
    n_end,
  };
}

export function useZTransformCalculation() {
  const [draft, setDraft] = useState<ZTransformDraftState>(readStoredDraft);
  const [loading, setLoading] = useState(false);
  const [results, setResults] = useState<ZTransformResults | null>(null);
  const [sequencePlot, setSequencePlot] = useState<ZSequencePlotData | null>(null);
  const [poleZeroPlot, setPoleZeroPlot] = useState<ZPoleZeroPlotData | null>(null);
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
    let payload: ZTransformRequest;
    try {
      payload = buildZTransformRequest(draft);
    } catch (err) {
      setGeneralError(err instanceof Error ? err.message : "Invalid inputs.");
      return;
    }

    setLoading(true);
    try {
      const response = await calculateZTransform(payload);
      setResults(response.results);
      const seqP = response.plots.find((p) => p.type === "z_sequence");
      const pzP = response.plots.find((p) => p.type === "z_pole_zero");
      setSequencePlot((seqP?.data as unknown as ZSequencePlotData) ?? null);
      setPoleZeroPlot((pzP?.data as unknown as ZPoleZeroPlotData) ?? null);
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
    setDraft(DEFAULT_Z_DRAFT);
    setResults(null);
    setSequencePlot(null);
    setPoleZeroPlot(null);
    setTables([]);
    setWarnings([]);
    setGeneralError(null);
  }, []);

  return {
    draft,
    setDraft,
    loading,
    results,
    sequencePlot,
    poleZeroPlot,
    tables,
    warnings,
    generalError,
    handleCalculate,
    handleReset,
  };
}
