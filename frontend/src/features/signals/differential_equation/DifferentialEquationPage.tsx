import React, { useState } from "react";
import { Activity, Clock, Info, Play, RefreshCw, RotateCcw } from "lucide-react";
import { LinearForcingInput } from "@/api/types";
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
import { DifferentialEquationPlot } from "./components/DifferentialEquationPlot";
import { DifferentialEquationResultsTable } from "./components/DifferentialEquationResultsTable";
import { useDifferentialEquationCalculation } from "./hooks/useDifferentialEquationCalculation";

const FORCING_PRESETS: {
  id: NonNullable<LinearForcingInput["preset"]>;
  label: string;
}[] = [
  { id: "step", label: "Step u(t)" },
  { id: "zero", label: "Zero-Input (Homogeneous)" },
  { id: "impulse", label: "Impulse δ(t)" },
  { id: "ramp", label: "Ramp t·u(t)" },
  { id: "sine", label: "Sine sin(ωt)" },
  { id: "exp_decay", label: "Exp Decay e^(-at)u(t)" },
];

export const DifferentialEquationPage: React.FC = () => {
  const [showDerivative, setShowDerivative] = useState(false);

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
  } = useDifferentialEquationCalculation();

  const busy = submitting || isPolling;

  return (
    <div className="container max-w-7xl py-6 space-y-6">
      <div className="space-y-1">
        <div className="flex items-center gap-2.5 flex-wrap">
          <Activity className="h-5 w-5 text-primary" />
          <h1 className="text-2xl font-bold tracking-tight">Differential Equation Solver</h1>
          <Badge variant={draft.solutionType === "numerical" ? "outline" : "secondary"}>
            {draft.solutionType === "numerical" ? "Numerical · Async (202)" : "Symbolic · Sync (200)"}
          </Badge>
          {isStale && <Badge variant="warning">Inputs Changed · Stale Result</Badge>}
        </div>
        <p className="text-sm text-muted-foreground">
          Solve linear constant-coefficient ODEs (orders 1–6) and general 1st/2nd-order text ODEs
          symbolically (with numerical fallback) or asynchronously via RK45/Radau integration.
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        <Card className="lg:col-span-5">
          <CardHeader className="pb-4">
            <CardTitle className="text-base">ODE Specification</CardTitle>
            <CardDescription className="text-xs">
              Choose solution type, ODE form, forcing term, and initial conditions.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="grid grid-cols-2 rounded-lg border border-border bg-muted/40 p-1">
              <button
                type="button"
                onClick={() => setDraft((prev) => ({ ...prev, solutionType: "symbolic" }))}
                className={`py-1.5 text-xs font-medium rounded-md transition-colors ${
                  draft.solutionType === "symbolic"
                    ? "bg-background text-foreground shadow-xs"
                    : "text-muted-foreground hover:text-foreground"
                }`}
              >
                Symbolic (Sync + Fallback)
              </button>
              <button
                type="button"
                onClick={() => setDraft((prev) => ({ ...prev, solutionType: "numerical" }))}
                className={`py-1.5 text-xs font-medium rounded-md transition-colors ${
                  draft.solutionType === "numerical"
                    ? "bg-background text-foreground shadow-xs"
                    : "text-muted-foreground hover:text-foreground"
                }`}
              >
                Numerical (Async Job)
              </button>
            </div>

            <div className="grid grid-cols-2 rounded-lg border border-border bg-muted/40 p-1">
              <button
                type="button"
                onClick={() => setDraft((prev) => ({ ...prev, odeKind: "linear" }))}
                className={`py-1.5 text-xs font-medium rounded-md transition-colors ${
                  draft.odeKind === "linear"
                    ? "bg-background text-foreground shadow-xs"
                    : "text-muted-foreground hover:text-foreground"
                }`}
              >
                Linear Coeffs (Order 1–6)
              </button>
              <button
                type="button"
                onClick={() => setDraft((prev) => ({ ...prev, odeKind: "text" }))}
                className={`py-1.5 text-xs font-medium rounded-md transition-colors ${
                  draft.odeKind === "text"
                    ? "bg-background text-foreground shadow-xs"
                    : "text-muted-foreground hover:text-foreground"
                }`}
              >
                Text ODE (Order 1–2)
              </button>
            </div>

            {draft.odeKind === "linear" ? (
              <div className="space-y-3 rounded-lg border border-border p-3 bg-muted/20">
                <div>
                  <label className="block text-[11px] text-muted-foreground mb-1">
                    LHS Coefficients [a_n, ..., a_1, a_0] (e.g. 1, 3, 2 for y'' + 3y' + 2y)
                  </label>
                  <Input
                    value={draft.lhsCoeffsText}
                    onChange={(e) =>
                      setDraft((prev) => ({ ...prev, lhsCoeffsText: e.target.value }))
                    }
                    className="h-8 text-xs font-mono"
                  />
                </div>

                <div className="flex items-center justify-between pt-1">
                  <span className="text-xs font-semibold">Forcing Term f(t)</span>
                  <div className="inline-flex rounded-md border border-border bg-background p-0.5 text-[11px]">
                    <button
                      type="button"
                      onClick={() => setDraft((prev) => ({ ...prev, forcingKind: "expression" }))}
                      className={`px-2 py-0.5 rounded-sm ${
                        draft.forcingKind === "expression"
                          ? "bg-primary text-primary-foreground font-medium"
                          : "text-muted-foreground"
                      }`}
                    >
                      Expression
                    </button>
                    <button
                      type="button"
                      onClick={() => setDraft((prev) => ({ ...prev, forcingKind: "preset" }))}
                      className={`px-2 py-0.5 rounded-sm ${
                        draft.forcingKind === "preset"
                          ? "bg-primary text-primary-foreground font-medium"
                          : "text-muted-foreground"
                      }`}
                    >
                      Preset
                    </button>
                  </div>
                </div>

                {draft.forcingKind === "expression" ? (
                  <Input
                    value={draft.forcingExpression}
                    onChange={(e) =>
                      setDraft((prev) => ({ ...prev, forcingExpression: e.target.value }))
                    }
                    placeholder="e.g. exp(-t) or sin(2*t) * u(t)"
                    className="h-8 text-xs font-mono"
                  />
                ) : (
                  <div className="space-y-2">
                    <select
                      value={draft.forcingPreset}
                      onChange={(e) =>
                        setDraft((prev) => ({
                          ...prev,
                          forcingPreset: e.target.value as NonNullable<
                            LinearForcingInput["preset"]
                          >,
                        }))
                      }
                      className="w-full h-8 rounded-md border border-input bg-background px-2 text-xs"
                    >
                      {FORCING_PRESETS.map((p) => (
                        <option key={p.id} value={p.id}>
                          {p.label}
                        </option>
                      ))}
                    </select>
                    {draft.forcingPreset !== "zero" && (
                      <div className="grid grid-cols-2 gap-2">
                        <div>
                          <label className="block text-[11px] text-muted-foreground mb-1">
                            Amplitude
                          </label>
                          <Input
                            value={draft.forcingAmplitude}
                            onChange={(e) =>
                              setDraft((prev) => ({ ...prev, forcingAmplitude: e.target.value }))
                            }
                            className="h-8 text-xs font-mono"
                          />
                        </div>
                        {draft.forcingPreset === "sine" && (
                          <div>
                            <label className="block text-[11px] text-muted-foreground mb-1">
                              Frequency ω
                            </label>
                            <Input
                              value={draft.forcingOmega}
                              onChange={(e) =>
                                setDraft((prev) => ({ ...prev, forcingOmega: e.target.value }))
                              }
                              className="h-8 text-xs font-mono"
                            />
                          </div>
                        )}
                        {draft.forcingPreset === "exp_decay" && (
                          <div>
                            <label className="block text-[11px] text-muted-foreground mb-1">
                              Decay a
                            </label>
                            <Input
                              value={draft.forcingDecay}
                              onChange={(e) =>
                                setDraft((prev) => ({ ...prev, forcingDecay: e.target.value }))
                              }
                              className="h-8 text-xs font-mono"
                            />
                          </div>
                        )}
                      </div>
                    )}
                  </div>
                )}
              </div>
            ) : (
              <div className="space-y-1.5 rounded-lg border border-border p-3 bg-muted/20">
                <label className="block text-[11px] text-muted-foreground">
                  ODE Equation in y, y', y'' and t
                </label>
                <Input
                  value={draft.textEquation}
                  onChange={(e) =>
                    setDraft((prev) => ({ ...prev, textEquation: e.target.value }))
                  }
                  placeholder="e.g. y'' + 0.5*y' + sin(y) = cos(t)"
                  className="h-9 text-xs font-mono"
                />
                <p className="text-[10px] text-muted-foreground">
                  Single dependent variable <code className="font-mono">y(t)</code>, order 1 or 2.
                </p>
              </div>
            )}

            <div>
              <label className="block text-[11px] text-muted-foreground mb-1">
                Initial Conditions [y(t₀), y'(t₀), ...] (comma separated; blank = zeros)
              </label>
              <Input
                value={draft.initialConditionsText}
                onChange={(e) =>
                  setDraft((prev) => ({ ...prev, initialConditionsText: e.target.value }))
                }
                placeholder="e.g. 1, 0"
                className="h-8 text-xs font-mono"
              />
            </div>

            <div className="grid grid-cols-3 gap-2">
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
                  t_end (auto)
                </label>
                <Input
                  value={draft.tEnd}
                  onChange={(e) => setDraft((prev) => ({ ...prev, tEnd: e.target.value }))}
                  placeholder="auto"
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
                      : "Solve ODE"}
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

        <div className="lg:col-span-7 space-y-4">
          {generalError && <ErrorBanner message={generalError} />}

          {isPolling && (
            <div className="flex items-center gap-2.5 rounded-lg border border-primary/40 bg-primary/5 px-4 py-3 text-xs">
              <RefreshCw className="h-4 w-4 animate-spin text-primary shrink-0" />
              <div>
                <span className="font-semibold">Numerical ODE job in progress: </span>
                <span className="capitalize font-mono">{jobState || "queued"}</span>
                <span className="text-muted-foreground ml-2">(polling every 2s)</span>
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

          <DifferentialEquationResultsTable results={results} tables={tables} />

          <Card>
            <CardHeader className="pb-2 flex flex-row items-center justify-between gap-2">
              <div>
                <CardTitle className="text-base">Solution Trajectory y(t)</CardTitle>
                <CardDescription className="text-xs">
                  Computed solution curve over [t_start, t_end].
                </CardDescription>
              </div>
              {plotData?.dy_dt && (
                <label className="inline-flex items-center gap-1.5 text-xs cursor-pointer select-none">
                  <input
                    type="checkbox"
                    checked={showDerivative}
                    onChange={(e) => setShowDerivative(e.target.checked)}
                    className="rounded border-input"
                  />
                  Show y'(t)
                </label>
              )}
            </CardHeader>
            <CardContent>
              <DifferentialEquationPlot plotData={plotData} showDerivative={showDerivative} />
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
};
