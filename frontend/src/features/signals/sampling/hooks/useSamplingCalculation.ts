import { useCallback, useEffect, useState } from "react";
import { calculateSampling } from "@/api/sampling";
import { extractApiErrorMessage } from "@/hooks/useAsyncJob";
import {
  SamplingComparisonPlotData,
  SamplingRequest,
  SamplingResults,
  TableWrapper,
  WarningItem,
} from "@/api/types";

export interface ToneDraftRow {
  amplitude: string;
  freqHz: string;
  phaseDeg: string;
}

export interface SamplingDraftState {
  signalKind: "tones" | "expression";
  components: ToneDraftRow[];
  dcOffset: string;
  expression: string;
  samplingRateHz: string;
  tStart: string;
  tEnd: string;
  numContinuousPoints: string;
}

export const DEFAULT_SAMPLING_DRAFT: SamplingDraftState = {
  signalKind: "tones",
  components: [
    { amplitude: "1", freqHz: "50", phaseDeg: "0" },
    { amplitude: "0.5", freqHz: "120", phaseDeg: "30" },
  ],
  dcOffset: "0",
  expression: "sin(2*pi*50*t) + 0.5*cos(2*pi*120*t)",
  samplingRateHz: "300",
  tStart: "0",
  tEnd: "",
  numContinuousPoints: "600",
};

const STORAGE_KEY = "ee_calc.signals.sampling:draft";

function parseFinite(raw: string, label: string): number {
  const num = Number(raw);
  if (raw.trim() === "" || !Number.isFinite(num)) {
    throw new Error(`${label} must be a valid finite number.`);
  }
  return num;
}

function readStoredDraft(): SamplingDraftState {
  try {
    const raw = window.localStorage.getItem(STORAGE_KEY);
    if (!raw) return DEFAULT_SAMPLING_DRAFT;
    const parsed = JSON.parse(raw) as Partial<SamplingDraftState>;
    return {
      ...DEFAULT_SAMPLING_DRAFT,
      ...parsed,
      components:
        Array.isArray(parsed.components) && parsed.components.length > 0
          ? parsed.components
          : DEFAULT_SAMPLING_DRAFT.components,
    };
  } catch {
    return DEFAULT_SAMPLING_DRAFT;
  }
}

export function buildSamplingRequest(draft: SamplingDraftState): SamplingRequest {
  const sampling_rate_hz = parseFinite(draft.samplingRateHz, "Sampling rate f_s");
  const t_start = parseFinite(draft.tStart, "t_start");
  const num_continuous_points = Math.round(
    parseFinite(draft.numContinuousPoints, "Continuous curve points")
  );
  const t_end = draft.tEnd.trim() ? parseFinite(draft.tEnd, "t_end") : undefined;

  if (draft.signalKind === "expression") {
    if (!draft.expression.trim()) {
      throw new Error("Signal expression cannot be empty.");
    }
    return {
      signal: { kind: "expression", expression: draft.expression.trim() },
      sampling_rate_hz,
      t_start,
      ...(t_end !== undefined ? { t_end } : {}),
      num_continuous_points,
    };
  }

  if (draft.components.length === 0) {
    throw new Error("At least one sinusoid component is required.");
  }

  return {
    signal: {
      kind: "tones",
      components: draft.components.map((c, idx) => ({
        amplitude: parseFinite(c.amplitude, `Tone ${idx + 1} amplitude`),
        freq_hz: parseFinite(c.freqHz, `Tone ${idx + 1} frequency`),
        phase_deg: parseFinite(c.phaseDeg, `Tone ${idx + 1} phase`),
      })),
      dc_offset: parseFinite(draft.dcOffset, "DC offset"),
    },
    sampling_rate_hz,
    t_start,
    ...(t_end !== undefined ? { t_end } : {}),
    num_continuous_points,
  };
}

export function useSamplingCalculation() {
  const [draft, setDraft] = useState<SamplingDraftState>(readStoredDraft);
  const [loading, setLoading] = useState(false);
  const [results, setResults] = useState<SamplingResults | null>(null);
  const [plotData, setPlotData] = useState<SamplingComparisonPlotData | null>(null);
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
    let payload: SamplingRequest;
    try {
      payload = buildSamplingRequest(draft);
    } catch (err) {
      setGeneralError(err instanceof Error ? err.message : "Invalid inputs.");
      return;
    }

    setLoading(true);
    try {
      const response = await calculateSampling(payload);
      setResults(response.results);
      const cmpPlot = response.plots.find((p) => p.type === "sampling_comparison");
      setPlotData((cmpPlot?.data as unknown as SamplingComparisonPlotData) ?? null);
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
    setDraft(DEFAULT_SAMPLING_DRAFT);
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
