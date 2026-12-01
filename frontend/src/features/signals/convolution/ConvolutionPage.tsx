import React from "react";
import {
  Activity,
  Clock,
  Info,
  Play,
  RefreshCw,
  RotateCcw,
} from "lucide-react";
import {
  ContinuousSignalPreset,
} from "@/api/types";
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
import { ConvolutionPlot } from "./components/ConvolutionPlot";
import { ConvolutionResultsTable } from "./components/ConvolutionResultsTable";
import {
  ContinuousSignalFormState,
  DiscreteSequenceFormState,
  useConvolutionCalculation,
} from "./hooks/useConvolutionCalculation";

const PRESET_OPTIONS: { id: ContinuousSignalPreset; label: string }[] = [
  { id: "rect", label: "Rect Pulse" },
  { id: "step", label: "Unit Step u(t)" },
  { id: "exp_decay", label: "Exp Decay" },
  { id: "ramp", label: "Ramp t·u(t)" },
  { id: "triangle", label: "Triangle Pulse" },
  { id: "sine_pulse", label: "Sine Pulse" },
];

interface ContinuousSignalEditorProps {
  title: string;
  signal: ContinuousSignalFormState;
  onChange: (next: ContinuousSignalFormState) => void;
}

const ContinuousSignalEditor: React.FC<ContinuousSignalEditorProps> = ({
  title,
  signal,
  onChange,
}) => {
  return (
    <div className="rounded-lg border border-border p-3 space-y-3 bg-muted/20">
      <div className="flex items-center justify-between gap-2">
        <span className="text-xs font-semibold">{title}</span>
        <div className="inline-flex rounded-md border border-border bg-background p-0.5 text-[11px]">
          <button
            type="button"
            onClick={() => onChange({ ...signal, kind: "preset" })}
            className={`px-2 py-0.5 rounded-sm transition-colors ${
              signal.kind === "preset"
                ? "bg-primary text-primary-foreground font-medium"
                : "text-muted-foreground hover:text-foreground"
            }`}
          >
            Preset
          </button>
          <button
            type="button"
            onClick={() => onChange({ ...signal, kind: "expression" })}
            className={`px-2 py-0.5 rounded-sm transition-colors ${
              signal.kind === "expression"
                ? "bg-primary text-primary-foreground font-medium"
                : "text-muted-foreground hover:text-foreground"
            }`}
          >
            Expression
          </button>
        </div>
      </div>

      {signal.kind === "preset" ? (
        <div className="space-y-2.5">
          <div>
            <label className="block text-[11px] font-medium text-muted-foreground mb-1">
              Waveform Preset
            </label>
            <select
              value={signal.preset}
              onChange={(e) =>
                onChange({ ...signal, preset: e.target.value as ContinuousSignalPreset })
              }
              className="w-full h-9 rounded-md border border-input bg-background px-2.5 text-xs focus:outline-none focus:ring-1 focus:ring-ring"
            >
              {PRESET_OPTIONS.map((opt) => (
                <option key={opt.id} value={opt.id}>
                  {opt.label}
                </option>
              ))}
            </select>
          </div>

          <div className="grid grid-cols-2 gap-2">
            <div>
              <label className="block text-[11px] text-muted-foreground mb-1">
                Amplitude
              </label>
              <Input
                value={signal.amplitude}
                onChange={(e) => onChange({ ...signal, amplitude: e.target.value })}
                className="h-8 text-xs font-mono"
              />
            </div>
            <div>
              <label className="block text-[11px] text-muted-foreground mb-1">
                Shift t₀ (s)
              </label>
              <Input
                value={signal.shift}
                onChange={(e) => onChange({ ...signal, shift: e.target.value })}
                className="h-8 text-xs font-mono"
              />
            </div>

            {(signal.preset === "rect" ||
              signal.preset === "triangle" ||
              signal.preset === "sine_pulse") && (
              <div>
                <label className="block text-[11px] text-muted-foreground mb-1">
                  Width W (s)
                </label>
                <Input
                  value={signal.width}
                  onChange={(e) => onChange({ ...signal, width: e.target.value })}
                  className="h-8 text-xs font-mono"
                />
              </div>
            )}

            {signal.preset === "exp_decay" && (
              <div>
                <label className="block text-[11px] text-muted-foreground mb-1">
                  Decay rate α
                </label>
                <Input
                  value={signal.decay}
                  onChange={(e) => onChange({ ...signal, decay: e.target.value })}
                  className="h-8 text-xs font-mono"
                />
              </div>
            )}

            {signal.preset === "sine_pulse" && (
              <div>
                <label className="block text-[11px] text-muted-foreground mb-1">
                  Frequency f (Hz)
                </label>
                <Input
                  value={signal.frequency}
                  onChange={(e) => onChange({ ...signal, frequency: e.target.value })}
                  className="h-8 text-xs font-mono"
                />
              </div>
            )}
          </div>
        </div>
      ) : (
        <div className="space-y-1.5">
          <label className="block text-[11px] text-muted-foreground">
            Expression in <code className="font-mono">t</code>
          </label>
          <Input
            value={signal.expression}
            onChange={(e) => onChange({ ...signal, expression: e.target.value })}
            placeholder="e.g. exp(-t) * u(t) + delta(t - 1)"
            className="h-8 text-xs font-mono"
          />
          <p className="text-[10px] text-muted-foreground">
            Supports <code className="font-mono">u(t)</code>,{" "}
            <code className="font-mono">ramp(t)</code>,{" "}
            <code className="font-mono">delta(t)</code>,{" "}
            <code className="font-mono">sinc(t)</code>, trig, <code className="font-mono">exp</code>.
          </p>
        </div>
      )}
    </div>
  );
};

interface DiscreteSequenceEditorProps {
  title: string;
  sequence: DiscreteSequenceFormState;
  onChange: (next: DiscreteSequenceFormState) => void;
}

const DiscreteSequenceEditor: React.FC<DiscreteSequenceEditorProps> = ({
  title,
  sequence,
  onChange,
}) => {
  return (
    <div className="rounded-lg border border-border p-3 space-y-3 bg-muted/20">
      <div className="flex items-center justify-between gap-2">
        <span className="text-xs font-semibold">{title}</span>
        <div className="inline-flex rounded-md border border-border bg-background p-0.5 text-[11px]">
          <button
            type="button"
            onClick={() => onChange({ ...sequence, kind: "sequence" })}
            className={`px-2 py-0.5 rounded-sm transition-colors ${
              sequence.kind === "sequence"
                ? "bg-primary text-primary-foreground font-medium"
                : "text-muted-foreground hover:text-foreground"
            }`}
          >
            Sequence
          </button>
          <button
            type="button"
            onClick={() => onChange({ ...sequence, kind: "expression" })}
            className={`px-2 py-0.5 rounded-sm transition-colors ${
              sequence.kind === "expression"
                ? "bg-primary text-primary-foreground font-medium"
                : "text-muted-foreground hover:text-foreground"
            }`}
          >
            Expression
          </button>
        </div>
      </div>

      {sequence.kind === "sequence" ? (
        <div className="space-y-2.5">
          <div>
            <label className="block text-[11px] text-muted-foreground mb-1">
              Sample Values (comma or space separated)
            </label>
            <Input
              value={sequence.valuesText}
              onChange={(e) => onChange({ ...sequence, valuesText: e.target.value })}
              placeholder="e.g. 1, 2, 3, 2, 1"
              className="h-8 text-xs font-mono"
            />
          </div>
          <div className="w-1/2">
            <label className="block text-[11px] text-muted-foreground mb-1">
              Start Index n₀
            </label>
            <Input
              value={sequence.startIndex}
              onChange={(e) => onChange({ ...sequence, startIndex: e.target.value })}
              className="h-8 text-xs font-mono"
            />
          </div>
        </div>
      ) : (
        <div className="space-y-2.5">
          <div>
            <label className="block text-[11px] text-muted-foreground mb-1">
              Finite-Horizon Expression in <code className="font-mono">n</code>
            </label>
            <Input
              value={sequence.expression}
              onChange={(e) => onChange({ ...sequence, expression: e.target.value })}
              placeholder="e.g. 0.5**n * u(n)"
              className="h-8 text-xs font-mono"
            />
          </div>
          <div className="grid grid-cols-2 gap-2">
            <div>
              <label className="block text-[11px] text-muted-foreground mb-1">
                n_start
              </label>
              <Input
                value={sequence.nStart}
                onChange={(e) => onChange({ ...sequence, nStart: e.target.value })}
                className="h-8 text-xs font-mono"
              />
            </div>
            <div>
              <label className="block text-[11px] text-muted-foreground mb-1">
                n_end
              </label>
              <Input
                value={sequence.nEnd}
                onChange={(e) => onChange({ ...sequence, nEnd: e.target.value })}
                className="h-8 text-xs font-mono"
              />
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export const ConvolutionPage: React.FC = () => {
  const {
    draft,
    setDraft,
    submitting,
    results,
    plotData,
    tables,
    warnings,
    generalError,
    isStale,
    jobState,
    isPolling,
    previousJobId,
    transientNotice,
    handleCalculate,
    handleCheckPreviousJob,
    handleReset,
  } = useConvolutionCalculation();

  const busy = submitting || isPolling;

  return (
    <div className="container max-w-7xl py-6 space-y-6">
      {/* Page Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div className="space-y-1">
          <div className="flex items-center gap-2.5 flex-wrap">
            <Activity className="h-5 w-5 text-primary" />
            <h1 className="text-2xl font-bold tracking-tight">Convolution Response</h1>
            <Badge variant={draft.mode === "continuous" ? "outline" : "secondary"}>
              {draft.mode === "continuous" ? "Async Job (202)" : "Sync Exact (200)"}
            </Badge>
            {isStale && <Badge variant="warning">Inputs Changed · Stale Result</Badge>}
          </div>
          <p className="text-sm text-muted-foreground">
            Compute continuous-time numerical approximation or exact discrete-time linear
            convolution <code className="font-mono text-xs">y = x * h</code>.
          </p>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        {/* Input Controls */}
        <Card className="lg:col-span-4">
          <CardHeader className="pb-4">
            <CardTitle className="text-base">Signal Configuration</CardTitle>
            <CardDescription className="text-xs">
              Select mode and define input x and impulse response h.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            {/* Mode Switch */}
            <div className="grid grid-cols-2 rounded-lg border border-border bg-muted/40 p-1">
              <button
                type="button"
                onClick={() => setDraft((prev) => ({ ...prev, mode: "continuous" }))}
                className={`py-1.5 text-xs font-medium rounded-md transition-colors ${
                  draft.mode === "continuous"
                    ? "bg-background text-foreground shadow-xs"
                    : "text-muted-foreground hover:text-foreground"
                }`}
              >
                Continuous x(t) * h(t)
              </button>
              <button
                type="button"
                onClick={() => setDraft((prev) => ({ ...prev, mode: "discrete" }))}
                className={`py-1.5 text-xs font-medium rounded-md transition-colors ${
                  draft.mode === "discrete"
                    ? "bg-background text-foreground shadow-xs"
                    : "text-muted-foreground hover:text-foreground"
                }`}
              >
                Discrete x[n] * h[n]
              </button>
            </div>

            {draft.mode === "continuous" ? (
              <div className="space-y-3">
                <ContinuousSignalEditor
                  title="Input Signal x(t)"
                  signal={draft.xContinuous}
                  onChange={(xContinuous) =>
                    setDraft((prev) => ({ ...prev, xContinuous }))
                  }
                />
                <ContinuousSignalEditor
                  title="Impulse Response h(t)"
                  signal={draft.hContinuous}
                  onChange={(hContinuous) =>
                    setDraft((prev) => ({ ...prev, hContinuous }))
                  }
                />

                <div className="rounded-lg border border-border p-3 space-y-2">
                  <div className="text-xs font-semibold">Evaluation Window</div>
                  <div className="grid grid-cols-3 gap-2">
                    <div>
                      <label className="block text-[11px] text-muted-foreground mb-1">
                        t_start (s)
                      </label>
                      <Input
                        value={draft.tStart}
                        onChange={(e) =>
                          setDraft((prev) => ({ ...prev, tStart: e.target.value }))
                        }
                        className="h-8 text-xs font-mono"
                      />
                    </div>
                    <div>
                      <label className="block text-[11px] text-muted-foreground mb-1">
                        t_end (s)
                      </label>
                      <Input
                        value={draft.tEnd}
                        onChange={(e) =>
                          setDraft((prev) => ({ ...prev, tEnd: e.target.value }))
                        }
                        className="h-8 text-xs font-mono"
                      />
                    </div>
                    <div>
                      <label className="block text-[11px] text-muted-foreground mb-1">
                        Points
                      </label>
                      <Input
                        value={draft.numPoints}
                        onChange={(e) =>
                          setDraft((prev) => ({ ...prev, numPoints: e.target.value }))
                        }
                        className="h-8 text-xs font-mono"
                      />
                    </div>
                  </div>
                </div>
              </div>
            ) : (
              <div className="space-y-3">
                <DiscreteSequenceEditor
                  title="Input Sequence x[n]"
                  sequence={draft.xDiscrete}
                  onChange={(xDiscrete) =>
                    setDraft((prev) => ({ ...prev, xDiscrete }))
                  }
                />
                <DiscreteSequenceEditor
                  title="Impulse Response h[n]"
                  sequence={draft.hDiscrete}
                  onChange={(hDiscrete) =>
                    setDraft((prev) => ({ ...prev, hDiscrete }))
                  }
                />
              </div>
            )}

            {/* Actions */}
            <div className="space-y-2 pt-1">
              <div className="flex gap-2">
                <Button
                  onClick={() => void handleCalculate()}
                  disabled={busy}
                  className="flex-1 gap-2"
                >
                  {busy ? (
                    <RefreshCw className="h-4 w-4 animate-spin" />
                  ) : (
                    <Play className="h-4 w-4" />
                  )}
                  {isPolling
                    ? `Polling (${jobState || "queued"})...`
                    : submitting
                      ? "Submitting..."
                      : "Calculate Convolution"}
                </Button>
                <Button
                  type="button"
                  variant="outline"
                  onClick={handleReset}
                  disabled={busy}
                  title="Reset to defaults"
                >
                  <RotateCcw className="h-4 w-4" />
                </Button>
              </div>

              {previousJobId && !isPolling && (
                <Button
                  type="button"
                  variant="outline"
                  size="sm"
                  onClick={() => void handleCheckPreviousJob()}
                  className="w-full text-xs gap-2"
                >
                  <Clock className="h-3.5 w-3.5" />
                  Check previous calculation
                </Button>
              )}
            </div>
          </CardContent>
        </Card>

        {/* Results Panel */}
        <div className="lg:col-span-8 space-y-4">
          {generalError && <ErrorBanner message={generalError} />}

          {isPolling && (
            <div className="flex items-center justify-between gap-3 rounded-lg border border-primary/40 bg-primary/5 px-4 py-3 text-xs">
              <div className="flex items-center gap-2.5">
                <RefreshCw className="h-4 w-4 animate-spin text-primary shrink-0" />
                <div>
                  <span className="font-semibold">Asynchronous calculation in progress: </span>
                  <span className="capitalize font-mono">{jobState || "queued"}</span>
                  <span className="text-muted-foreground ml-2">(polling every 2s)</span>
                </div>
              </div>
            </div>
          )}

          {transientNotice && (
            <div className="flex items-center gap-2 rounded-lg border border-amber-500/40 bg-amber-500/10 px-4 py-2.5 text-xs text-amber-800 dark:text-amber-200">
              <Info className="h-4 w-4 shrink-0" />
              <span>{transientNotice}</span>
            </div>
          )}

          {isStale && (
            <div className="flex items-center gap-2 rounded-lg border border-amber-500/40 bg-amber-500/10 px-4 py-2.5 text-xs text-amber-800 dark:text-amber-200">
              <Info className="h-4 w-4 shrink-0" />
              <span>Inputs have changed since this result was computed. Recalculate to update.</span>
            </div>
          )}

          <WarningBanner warnings={warnings} />

          <Card>
            <CardHeader className="pb-2">
              <CardTitle className="text-base">
                {results?.mode === "discrete"
                  ? "Discrete-Time Signals & Convolution Response"
                  : "Continuous-Time Signals & Convolution Response"}
              </CardTitle>
              <CardDescription className="text-xs">
                Stacked synchronized axes showing x, h, and resulting output y = x * h.
              </CardDescription>
            </CardHeader>
            <CardContent>
              <ConvolutionPlot plotData={plotData} />
            </CardContent>
          </Card>

          <ConvolutionResultsTable results={results} tables={tables} />
        </div>
      </div>
    </div>
  );
};

