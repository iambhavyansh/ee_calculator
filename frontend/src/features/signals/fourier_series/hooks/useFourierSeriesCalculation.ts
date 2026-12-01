import { useCallback, useEffect, useState } from "react";
import { calculateFourierSeries } from "@/api/fourierSeries";
import { extractApiErrorMessage } from "@/hooks/useAsyncJob";
import {
  FourierPreset,
  FourierReconstructionPlotData,
  FourierSeriesRequest,
  FourierSeriesResults,
  FourierSpectrumPlotData,
  TableWrapper,
  WarningItem,
} from "@/api/types";

export interface PiecewiseSegmentDraft {
  start: string;
  end: string;
  expression: string;
}

export interface FourierSeriesDraftState {
  inputType: "piecewise" | "preset";
  period: string;
  tStart: string;
  segments: PiecewiseSegmentDraft[];
  preset: FourierPreset;
  amplitude: string;
  dutyCycle: string;
  dcOffset: string;
  numHarmonics: string;
  numPlotPoints: string;
}

export const DEFAULT_FOURIER_DRAFT: FourierSeriesDraftState = {
  inputType: "piecewise",
  period: "2",
  tStart: "-1",
  segments: [
    { start: "-1", end: "0", expression: "0" },
    { start: "0", end: "1", expression: "1" },
  ],
  preset: "square",
  amplitude: "1",
  dutyCycle: "0.5",
  dcOffset: "0",
  numHarmonics: "10",
  numPlotPoints: "800",
};

const STORAGE_KEY = "ee_calc.signals.fourier_series:draft";

function parseFinite(raw: string, label: string): number {
  const num = Number(raw);
  if (raw.trim() === "" || !Number.isFinite(num)) {
    throw new Error(`${label} must be a valid finite number.`);
  }
  return num;
}

function readStoredDraft(): FourierSeriesDraftState {
  try {
    const raw = window.localStorage.getItem(STORAGE_KEY);
    if (!raw) return DEFAULT_FOURIER_DRAFT;
    const parsed = JSON.parse(raw) as Partial<FourierSeriesDraftState>;
    return {
      ...DEFAULT_FOURIER_DRAFT,
      ...parsed,
      segments:
        Array.isArray(parsed.segments) && parsed.segments.length > 0
          ? parsed.segments
          : DEFAULT_FOURIER_DRAFT.segments,
    };
  } catch {
    return DEFAULT_FOURIER_DRAFT;
  }
}

export function buildFourierSeriesRequest(
  draft: FourierSeriesDraftState
): FourierSeriesRequest {
  const period = parseFinite(draft.period, "Period T");
  const numHarmonics = Math.round(parseFinite(draft.numHarmonics, "Number of harmonics"));
  const numPlotPoints = Math.round(parseFinite(draft.numPlotPoints, "Plot points"));

  if (draft.inputType === "preset") {
    return {
      input: {
        type: "preset",
        preset: draft.preset,
        period,
        amplitude: parseFinite(draft.amplitude, "Amplitude"),
        duty_cycle: parseFinite(draft.dutyCycle, "Duty cycle"),
        dc_offset: parseFinite(draft.dcOffset, "DC offset"),
      },
      num_harmonics: numHarmonics,
      num_plot_points: numPlotPoints,
    };
  }

  if (draft.segments.length === 0) {
    throw new Error("At least one piecewise segment is required.");
  }

  return {
    input: {
      type: "piecewise",
      period,
      t_start: parseFinite(draft.tStart, "Period start t₀"),
      segments: draft.segments.map((seg, idx) => {
        if (!seg.expression.trim()) {
          throw new Error(`Segment ${idx + 1} expression cannot be empty.`);
        }
        return {
          start: parseFinite(seg.start, `Segment ${idx + 1} start`),
          end: parseFinite(seg.end, `Segment ${idx + 1} end`),
          expression: seg.expression.trim(),
        };
      }),
    },
    num_harmonics: numHarmonics,
    num_plot_points: numPlotPoints,
  };
}

export function useFourierSeriesCalculation() {
  const [draft, setDraft] = useState<FourierSeriesDraftState>(readStoredDraft);
  const [loading, setLoading] = useState(false);
  const [results, setResults] = useState<FourierSeriesResults | null>(null);
  const [reconstructionPlot, setReconstructionPlot] =
    useState<FourierReconstructionPlotData | null>(null);
  const [spectrumPlot, setSpectrumPlot] = useState<FourierSpectrumPlotData | null>(null);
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
    let payload: FourierSeriesRequest;
    try {
      payload = buildFourierSeriesRequest(draft);
    } catch (err) {
      setGeneralError(err instanceof Error ? err.message : "Invalid Fourier inputs.");
      return;
    }

    setLoading(true);
    try {
      const response = await calculateFourierSeries(payload);
      setResults(response.results);
      const recon = response.plots.find((p) => p.type === "fourier_reconstruction");
      const spec = response.plots.find((p) => p.type === "fourier_spectrum");
      setReconstructionPlot(
        (recon?.data as unknown as FourierReconstructionPlotData) ?? null
      );
      setSpectrumPlot((spec?.data as unknown as FourierSpectrumPlotData) ?? null);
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
    setDraft(DEFAULT_FOURIER_DRAFT);
    setResults(null);
    setReconstructionPlot(null);
    setSpectrumPlot(null);
    setTables([]);
    setWarnings([]);
    setGeneralError(null);
  }, []);

  return {
    draft,
    setDraft,
    loading,
    results,
    reconstructionPlot,
    spectrumPlot,
    tables,
    warnings,
    generalError,
    handleCalculate,
    handleReset,
  };
}

