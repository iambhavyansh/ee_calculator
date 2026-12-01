import React, { useState } from "react";
import { Activity, Play, Plus, RefreshCw, RotateCcw, Trash2 } from "lucide-react";
import { FourierPreset } from "@/api/types";
import { ErrorBanner } from "@/components/feedback/ErrorBanner";
import { WarningBanner } from "@/components/feedback/WarningBanner";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { FourierPlot } from "./components/FourierPlot";
import { FourierResultsTable } from "./components/FourierResultsTable";
import { useFourierSeriesCalculation } from "./hooks/useFourierSeriesCalculation";

const PRESET_OPTIONS: { id: FourierPreset; label: string }[] = [
  { id: "square", label: "Square Wave" },
  { id: "triangle", label: "Triangle Wave" },
  { id: "sawtooth", label: "Sawtooth Wave" },
  { id: "half_wave", label: "Half-Wave Rectified Sine" },
  { id: "full_wave", label: "Full-Wave Rectified Sine" },
];

export const FourierSeriesPage: React.FC = () => {
  const [plotTab, setPlotTab] = useState<"reconstruction" | "spectrum">("reconstruction");

  const {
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
  } = useFourierSeriesCalculation();

  const updateSegment = (idx: number, field: "start" | "end" | "expression", val: string) => {
    setDraft((prev) => ({
      ...prev,
      segments: prev.segments.map((seg, i) => (i === idx ? { ...seg, [field]: val } : seg)),
    }));
  };

  const addSegment = () => {
    setDraft((prev) => {
      const lastEnd =
        prev.segments.length > 0 ? prev.segments[prev.segments.length - 1].end : prev.tStart;
      const tEnd = String(Number(prev.tStart) + Number(prev.period));
      return {
        ...prev,
        segments: [...prev.segments, { start: lastEnd, end: tEnd, expression: "0" }],
      };
    });
  };

  const removeSegment = (idx: number) => {
    setDraft((prev) => ({
      ...prev,
      segments: prev.segments.filter((_, i) => i !== idx),
    }));
  };

  return (
    <div className="container max-w-7xl py-6 space-y-6">
      <div className="space-y-1">
        <div className="flex items-center gap-2.5 flex-wrap">
          <Activity className="h-5 w-5 text-primary" />
          <h1 className="text-2xl font-bold tracking-tight">Fourier Series Calculator</h1>
          <Badge variant="secondary">Sync</Badge>
        </div>
        <p className="text-sm text-muted-foreground">
          Analyze periodic piecewise expressions or standard waveforms to obtain{" "}
          <code className="font-mono text-xs">a₀, aₙ, bₙ</code> coefficients, harmonic spectrum,
          Parseval power check, and <code className="font-mono text-xs">N</code>-harmonic
          reconstruction.
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        {/* Input Column */}
        <Card className="lg:col-span-5">
          <CardHeader className="pb-4">
            <CardTitle className="text-base">Periodic Signal Definition</CardTitle>
            <CardDescription className="text-xs">
              Define a piecewise period table or choose a standard periodic waveform.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="grid grid-cols-2 rounded-lg border border-border bg-muted/40 p-1">
              <button
                type="button"
                onClick={() => setDraft((prev) => ({ ...prev, inputType: "piecewise" }))}
                className={`py-1.5 text-xs font-medium rounded-md transition-colors ${
                  draft.inputType === "piecewise"
                    ? "bg-background text-foreground shadow-xs"
                    : "text-muted-foreground hover:text-foreground"
                }`}
              >
                Piecewise Segments
              </button>
              <button
                type="button"
                onClick={() => setDraft((prev) => ({ ...prev, inputType: "preset" }))}
                className={`py-1.5 text-xs font-medium rounded-md transition-colors ${
                  draft.inputType === "preset"
                    ? "bg-background text-foreground shadow-xs"
                    : "text-muted-foreground hover:text-foreground"
                }`}
              >
                Standard Presets
              </button>
            </div>

            <div className="grid grid-cols-2 gap-2.5">
              <div>
                <label className="block text-[11px] text-muted-foreground mb-1">
                  Fundamental Period T (s)
                </label>
                <Input
                  value={draft.period}
                  onChange={(e) => setDraft((prev) => ({ ...prev, period: e.target.value }))}
                  className="h-8 text-xs font-mono"
                />
              </div>

              {draft.inputType === "piecewise" ? (
                <div>
                  <label className="block text-[11px] text-muted-foreground mb-1">
                    Period Start t₀ (s)
                  </label>
                  <Input
                    value={draft.tStart}
                    onChange={(e) => setDraft((prev) => ({ ...prev, tStart: e.target.value }))}
                    className="h-8 text-xs font-mono"
                  />
                </div>
              ) : (
                <div>
                  <label className="block text-[11px] text-muted-foreground mb-1">
                    Waveform
                  </label>
                  <select
                    value={draft.preset}
                    onChange={(e) =>
                      setDraft((prev) => ({ ...prev, preset: e.target.value as FourierPreset }))
                    }
                    className="w-full h-8 rounded-md border border-input bg-background px-2.5 text-xs"
                  >
                    {PRESET_OPTIONS.map((opt) => (
                      <option key={opt.id} value={opt.id}>
                        {opt.label}
                      </option>
                    ))}
                  </select>
                </div>
              )}
            </div>

            {draft.inputType === "piecewise" ? (
              <div className="space-y-2 rounded-lg border border-border p-3 bg-muted/20">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-semibold">
                    Segments within [{draft.tStart || "0"}, {Number(draft.tStart || 0) + Number(draft.period || 0)}]
                  </span>
                  <Button
                    type="button"
                    variant="outline"
                    size="sm"
                    onClick={addSegment}
                    disabled={draft.segments.length >= 20}
                    className="h-7 px-2 text-[11px] gap-1"
                  >
                    <Plus className="h-3 w-3" />
                    Add Row
                  </Button>
                </div>

                <div className="space-y-2">
                  {draft.segments.map((seg, idx) => (
                    <div
                      key={idx}
                      className="grid grid-cols-12 gap-1.5 items-center"
                    >
                      <Input
                        value={seg.start}
                        onChange={(e) => updateSegment(idx, "start", e.target.value)}
                        placeholder="start"
                        className="col-span-3 h-8 text-xs font-mono"
                      />
                      <Input
                        value={seg.end}
                        onChange={(e) => updateSegment(idx, "end", e.target.value)}
                        placeholder="end"
                        className="col-span-3 h-8 text-xs font-mono"
                      />
                      <Input
                        value={seg.expression}
                        onChange={(e) => updateSegment(idx, "expression", e.target.value)}
                        placeholder="expr in t"
                        className="col-span-5 h-8 text-xs font-mono"
                      />
                      <button
                        type="button"
                        onClick={() => removeSegment(idx)}
                        disabled={draft.segments.length <= 1}
                        className="col-span-1 flex items-center justify-center h-8 text-muted-foreground hover:text-destructive disabled:opacity-30"
                        title="Remove segment"
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                      </button>
                    </div>
                  ))}
                </div>
                <p className="text-[10px] text-muted-foreground">
                  Columns: <code className="font-mono">start</code>,{" "}
                  <code className="font-mono">end</code>, and{" "}
                  <code className="font-mono">expression(t)</code>. Any uncovered gaps default to 0.
                </p>
              </div>
            ) : (
              <div className="grid grid-cols-3 gap-2 rounded-lg border border-border p-3 bg-muted/20">
                <div>
                  <label className="block text-[11px] text-muted-foreground mb-1">
                    Amplitude
                  </label>
                  <Input
                    value={draft.amplitude}
                    onChange={(e) =>
                      setDraft((prev) => ({ ...prev, amplitude: e.target.value }))
                    }
                    className="h-8 text-xs font-mono"
                  />
                </div>
                <div>
                  <label className="block text-[11px] text-muted-foreground mb-1">
                    DC Offset
                  </label>
                  <Input
                    value={draft.dcOffset}
                    onChange={(e) =>
                      setDraft((prev) => ({ ...prev, dcOffset: e.target.value }))
                    }
                    className="h-8 text-xs font-mono"
                  />
                </div>
                {draft.preset === "square" && (
                  <div>
                    <label className="block text-[11px] text-muted-foreground mb-1">
                      Duty (0–1)
                    </label>
                    <Input
                      value={draft.dutyCycle}
                      onChange={(e) =>
                        setDraft((prev) => ({ ...prev, dutyCycle: e.target.value }))
                      }
                      className="h-8 text-xs font-mono"
                    />
                  </div>
                )}
              </div>
            )}

            <div className="grid grid-cols-2 gap-2.5">
              <div>
                <label className="block text-[11px] text-muted-foreground mb-1">
                  Harmonics N (1–50)
                </label>
                <Input
                  value={draft.numHarmonics}
                  onChange={(e) =>
                    setDraft((prev) => ({ ...prev, numHarmonics: e.target.value }))
                  }
                  className="h-8 text-xs font-mono"
                />
              </div>
              <div>
                <label className="block text-[11px] text-muted-foreground mb-1">
                  Plot Samples
                </label>
                <Input
                  value={draft.numPlotPoints}
                  onChange={(e) =>
                    setDraft((prev) => ({ ...prev, numPlotPoints: e.target.value }))
                  }
                  className="h-8 text-xs font-mono"
                />
              </div>
            </div>

            <div className="flex gap-2 pt-1">
              <Button
                onClick={() => void handleCalculate()}
                disabled={loading}
                className="flex-1 gap-2"
              >
                {loading ? (
                  <RefreshCw className="h-4 w-4 animate-spin" />
                ) : (
                  <Play className="h-4 w-4" />
                )}
                {loading ? "Computing..." : "Calculate Fourier Series"}
              </Button>
              <Button
                type="button"
                variant="outline"
                onClick={handleReset}
                disabled={loading}
                title="Reset to defaults"
              >
                <RotateCcw className="h-4 w-4" />
              </Button>
            </div>
          </CardContent>
        </Card>

        {/* Results Column */}
        <div className="lg:col-span-7 space-y-4">
          {generalError && <ErrorBanner message={generalError} />}
          <WarningBanner warnings={warnings} />

          <Card>
            <CardHeader className="pb-2 flex flex-row items-center justify-between gap-2">
              <div>
                <CardTitle className="text-base">
                  {plotTab === "reconstruction"
                    ? "Waveform Reconstruction (2 Periods)"
                    : "Harmonic Magnitude Spectrum"}
                </CardTitle>
                <CardDescription className="text-xs">
                  Compare partial-sum approximation against the exact periodic input or inspect
                  harmonic amplitudes.
                </CardDescription>
              </div>
              <div className="inline-flex rounded-md border border-border bg-muted/40 p-0.5 text-xs shrink-0">
                <button
                  type="button"
                  onClick={() => setPlotTab("reconstruction")}
                  className={`px-2.5 py-1 rounded-sm transition-colors ${
                    plotTab === "reconstruction"
                      ? "bg-background font-medium shadow-xs"
                      : "text-muted-foreground hover:text-foreground"
                  }`}
                >
                  Waveform
                </button>
                <button
                  type="button"
                  onClick={() => setPlotTab("spectrum")}
                  className={`px-2.5 py-1 rounded-sm transition-colors ${
                    plotTab === "spectrum"
                      ? "bg-background font-medium shadow-xs"
                      : "text-muted-foreground hover:text-foreground"
                  }`}
                >
                  Spectrum
                </button>
              </div>
            </CardHeader>
            <CardContent>
              <FourierPlot
                reconstruction={reconstructionPlot}
                spectrum={spectrumPlot}
                activeTab={plotTab}
              />
            </CardContent>
          </Card>

          <FourierResultsTable results={results} tables={tables} />
        </div>
      </div>
    </div>
  );
};

