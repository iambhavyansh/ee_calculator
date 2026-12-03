import { useCallback, useEffect, useState } from "react";
import { calculateWaveform } from "@/api/waveform";
import { extractApiErrorMessage } from "@/hooks/useAsyncJob";
import {
  TableWrapper,
  WarningItem,
  WaveformPlotData,
  WaveformRequest,
  WaveformResults,
  WaveformType,
} from "@/api/types";

export interface WaveformDraftState {
  waveformType: WaveformType;
  amplitude: string;
  frequencyHz: string;
  phaseDeg: string;
  dcOffset: string;
  dutyCycle: string;
  delayS: string;
  pulseWidthS: string;
  phaseSequence: "ABC" | "ACB";
  tStart: string;
  tEnd: string;
  numPoints: string;
}

export const DEFAULT_WAVEFORM_DRAFT: WaveformDraftState = {
  waveformType: "sine",
  amplitude: "5",
  frequencyHz: "50",
  phaseDeg: "0",
  dcOffset: "0",
  dutyCycle: "0.5",
  delayS: "0",
  pulseWidthS: "0.005",
  phaseSequence: "ABC",
  tStart: "0",
  tEnd: "",
  numPoints: "800",
};

const STORAGE_KEY = "ee_calc.signals.waveform:draft";

function parseFinite(raw: string, label: string): number {
  const num = Number(raw);
  if (raw.trim() === "" || !Number.isFinite(num)) {
    throw new Error(`${label} must be a valid finite number.`);
  }
  return num;
}

function readStoredDraft(): WaveformDraftState {
  try {
    const raw = window.localStorage.getItem(STORAGE_KEY);
    if (!raw) return DEFAULT_WAVEFORM_DRAFT;
    return { ...DEFAULT_WAVEFORM_DRAFT, ...JSON.parse(raw) };
  } catch {
    return DEFAULT_WAVEFORM_DRAFT;
  }
}

export function buildWaveformRequest(draft: WaveformDraftState): WaveformRequest {
  const t_start = parseFinite(draft.tStart, "t_start");
  const num_points = Math.round(parseFinite(draft.numPoints, "Points"));
  const t_end = draft.tEnd.trim() ? parseFinite(draft.tEnd, "t_end") : undefined;

  return {
    waveform_type: draft.waveformType,
    amplitude: parseFinite(draft.amplitude, "Amplitude"),
    frequency_hz: parseFinite(draft.frequencyHz, "Frequency"),
    phase_deg: parseFinite(draft.phaseDeg, "Phase"),
    dc_offset: parseFinite(draft.dcOffset, "DC offset"),
    duty_cycle: parseFinite(draft.dutyCycle, "Duty cycle"),
    delay_s: parseFinite(draft.delayS, "Delay"),
    pulse_width_s: parseFinite(draft.pulseWidthS, "Pulse width"),
    phase_sequence: draft.phaseSequence,
    t_start,
    ...(t_end !== undefined ? { t_end } : {}),
    num_points,
  };
}

export function useWaveformCalculation() {
  const [draft, setDraft] = useState<WaveformDraftState>(readStoredDraft);
  const [loading, setLoading] = useState(false);
  const [results, setResults] = useState<WaveformResults | null>(null);
  const [plotData, setPlotData] = useState<WaveformPlotData | null>(null);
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
    let payload: WaveformRequest;
    try {
      payload = buildWaveformRequest(draft);
    } catch (err) {
      setGeneralError(err instanceof Error ? err.message : "Invalid inputs.");
      return;
    }

    setLoading(true);
    try {
      const response = await calculateWaveform(payload);
      setResults(response.results);
      const wfPlot = response.plots.find((p) => p.type === "waveform");
      setPlotData((wfPlot?.data as unknown as WaveformPlotData) ?? null);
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
    setDraft(DEFAULT_WAVEFORM_DRAFT);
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
