import React from "react";
import { Activity, Play, Plus, RefreshCw, RotateCcw, Trash2 } from "lucide-react";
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
import { SamplingPlot } from "./components/SamplingPlot";
import { SamplingResultsTable } from "./components/SamplingResultsTable";
import { useSamplingCalculation } from "./hooks/useSamplingCalculation";

export const SamplingPage: React.FC = () => {
  const {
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
  } = useSamplingCalculation();

  const updateTone = (idx: number, field: "amplitude" | "freqHz" | "phaseDeg", val: string) => {
    setDraft((prev) => ({
      ...prev,
      components: prev.components.map((c, i) => (i === idx ? { ...c, [field]: val } : c)),
    }));
  };

  const addTone = () => {
    setDraft((prev) => ({
      ...prev,
      components: [...prev.components, { amplitude: "1", freqHz: "100", phaseDeg: "0" }],
    }));
  };

  const removeTone = (idx: number) => {
    setDraft((prev) => ({
      ...prev,
      components: prev.components.filter((_, i) => i !== idx),
    }));
  };

  return (
    <div className="container max-w-7xl py-6 space-y-6">
      <div className="space-y-1">
        <div className="flex items-center gap-2.5 flex-wrap">
          <Activity className="h-5 w-5 text-primary" />
          <h1 className="text-2xl font-bold tracking-tight">Sampling Calculator</h1>
          <Badge variant="secondary">Sync · Nyquist Check</Badge>
        </div>
        <p className="text-sm text-muted-foreground">
          Compute Nyquist rate, minimum sampling frequency (<code className="font-mono text-xs">2·f_max</code>),
          check a supplied sampling rate <code className="font-mono text-xs">f_s</code>, and visualize
          sampled points against the original continuous signal.
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        <Card className="lg:col-span-5">
          <CardHeader className="pb-4">
            <CardTitle className="text-base">Signal & Sampling Rate</CardTitle>
            <CardDescription className="text-xs">
              Define multi-tone sinusoids or a custom expression in t and supply f_s (Hz).
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="grid grid-cols-2 rounded-lg border border-border bg-muted/40 p-1">
              <button
                type="button"
                onClick={() => setDraft((prev) => ({ ...prev, signalKind: "tones" }))}
                className={`py-1.5 text-xs font-medium rounded-md transition-colors ${
                  draft.signalKind === "tones"
                    ? "bg-background text-foreground shadow-xs"
                    : "text-muted-foreground hover:text-foreground"
                }`}
              >
                Multi-Tone Sinusoids
              </button>
              <button
                type="button"
                onClick={() => setDraft((prev) => ({ ...prev, signalKind: "expression" }))}
                className={`py-1.5 text-xs font-medium rounded-md transition-colors ${
                  draft.signalKind === "expression"
                    ? "bg-background text-foreground shadow-xs"
                    : "text-muted-foreground hover:text-foreground"
                }`}
              >
                Symbolic Expression
              </button>
            </div>

            {draft.signalKind === "tones" ? (
              <div className="space-y-2.5 rounded-lg border border-border p-3 bg-muted/20">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-semibold">Sinusoid Components</span>
                  <Button
                    type="button"
                    variant="outline"
                    size="sm"
                    onClick={addTone}
                    disabled={draft.components.length >= 20}
                    className="h-7 px-2 text-[11px] gap-1"
                  >
                    <Plus className="h-3 w-3" />
                    Add Tone
                  </Button>
                </div>

                <div className="grid grid-cols-12 gap-1.5 text-[10px] text-muted-foreground px-0.5">
                  <span className="col-span-4">Amplitude</span>
                  <span className="col-span-4">Freq (Hz)</span>
                  <span className="col-span-3">Phase (°)</span>
                </div>

                {draft.components.map((comp, idx) => (
                  <div key={idx} className="grid grid-cols-12 gap-1.5 items-center">
                    <Input
                      value={comp.amplitude}
                      onChange={(e) => updateTone(idx, "amplitude", e.target.value)}
                      className="col-span-4 h-8 text-xs font-mono"
                    />
                    <Input
                      value={comp.freqHz}
                      onChange={(e) => updateTone(idx, "freqHz", e.target.value)}
                      className="col-span-4 h-8 text-xs font-mono"
                    />
                    <Input
                      value={comp.phaseDeg}
                      onChange={(e) => updateTone(idx, "phaseDeg", e.target.value)}
                      className="col-span-3 h-8 text-xs font-mono"
                    />
                    <button
                      type="button"
                      onClick={() => removeTone(idx)}
                      disabled={draft.components.length <= 1}
                      className="col-span-1 flex items-center justify-center h-8 text-muted-foreground hover:text-destructive disabled:opacity-30"
                      title="Remove component"
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  </div>
                ))}

                <div className="w-1/2 pt-1">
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
              </div>
            ) : (
              <div className="space-y-1.5 rounded-lg border border-border p-3 bg-muted/20">
                <label className="block text-[11px] text-muted-foreground">
                  Expression x(t)
                </label>
                <Input
                  value={draft.expression}
                  onChange={(e) =>
                    setDraft((prev) => ({ ...prev, expression: e.target.value }))
                  }
                  placeholder="e.g. sin(2*pi*50*t) + 0.5*cos(2*pi*120*t)"
                  className="h-9 text-xs font-mono"
                />
                <p className="text-[10px] text-muted-foreground">
                  Supports trig sums/products & <code className="font-mono">sinc</code> bandwidth
                  detection; non-bandlimited functions plot cleanly with omitted Nyquist rate.
                </p>
              </div>
            )}

            <div className="grid grid-cols-2 gap-2.5">
              <div>
                <label className="block text-[11px] text-muted-foreground mb-1">
                  Sampling Rate f_s (Hz)
                </label>
                <Input
                  value={draft.samplingRateHz}
                  onChange={(e) =>
                    setDraft((prev) => ({ ...prev, samplingRateHz: e.target.value }))
                  }
                  className="h-8 text-xs font-mono"
                />
              </div>
              <div>
                <label className="block text-[11px] text-muted-foreground mb-1">
                  Curve Points (100–3000)
                </label>
                <Input
                  value={draft.numContinuousPoints}
                  onChange={(e) =>
                    setDraft((prev) => ({ ...prev, numContinuousPoints: e.target.value }))
                  }
                  className="h-8 text-xs font-mono"
                />
              </div>
            </div>

            <div className="grid grid-cols-2 gap-2.5">
              <div>
                <label className="block text-[11px] text-muted-foreground mb-1">
                  t_start (s)
                </label>
                <Input
                  value={draft.tStart}
                  onChange={(e) => setDraft((prev) => ({ ...prev, tStart: e.target.value }))}
                  className="h-8 text-xs font-mono"
                />
              </div>
              <div>
                <label className="block text-[11px] text-muted-foreground mb-1">
                  t_end (s, blank = auto)
                </label>
                <Input
                  value={draft.tEnd}
                  onChange={(e) => setDraft((prev) => ({ ...prev, tEnd: e.target.value }))}
                  placeholder="auto"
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
                {loading ? "Analyzing..." : "Check Sampling Rate"}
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

        <div className="lg:col-span-7 space-y-4">
          {generalError && <ErrorBanner message={generalError} />}
          <WarningBanner warnings={warnings} />

          <SamplingResultsTable results={results} tables={tables} />

          <Card>
            <CardHeader className="pb-2">
              <CardTitle className="text-base">Original vs. Sampled Waveform</CardTitle>
              <CardDescription className="text-xs">
                Continuous signal x(t) overlaid with discrete samples x(nT_s).
              </CardDescription>
            </CardHeader>
            <CardContent>
              <SamplingPlot plotData={plotData} />
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
};
