import React from "react";
import { Activity, Play, RefreshCw, RotateCcw } from "lucide-react";
import { LaplaceForwardPreset } from "@/api/types";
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
import { LaplacePlot } from "./components/LaplacePlot";
import { LaplaceResultsTable } from "./components/LaplaceResultsTable";
import { useLaplaceCalculation } from "./hooks/useLaplaceCalculation";

const FORWARD_PRESETS: { id: LaplaceForwardPreset; label: string }[] = [
  { id: "damped_cosine", label: "Damped Cosine e^(-at)cos(ωt)u(t)" },
  { id: "damped_sine", label: "Damped Sine e^(-at)sin(ωt)u(t)" },
  { id: "exp_decay", label: "Exponential e^(-at)u(t)" },
  { id: "step", label: "Unit Step u(t)" },
  { id: "shifted_step", label: "Shifted Step u(t - t₀)" },
  { id: "ramp", label: "Ramp t·u(t)" },
  { id: "impulse", label: "Dirac Impulse δ(t - t₀)" },
];

export const LaplacePage: React.FC = () => {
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
  } = useLaplaceCalculation();

  return (
    <div className="container max-w-7xl py-6 space-y-6">
      <div className="space-y-1">
        <div className="flex items-center gap-2.5 flex-wrap">
          <Activity className="h-5 w-5 text-primary" />
          <h1 className="text-2xl font-bold tracking-tight">Laplace Transform</h1>
          <Badge variant="secondary">Sync · Symbolic</Badge>
        </div>
        <p className="text-sm text-muted-foreground">
          Compute unilateral forward (<code className="font-mono text-xs">L&#123;x(t)&#125;</code>)
          and inverse (<code className="font-mono text-xs">L⁻¹&#123;X(s)&#125;</code>) Laplace
          transforms with partial fractions, poles/zeros, ROC, and initial/final value checks.
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        <Card className="lg:col-span-5">
          <CardHeader className="pb-4">
            <CardTitle className="text-base">Transform Input</CardTitle>
            <CardDescription className="text-xs">
              Select transform direction and enter an expression or structured form.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="grid grid-cols-2 rounded-lg border border-border bg-muted/40 p-1">
              <button
                type="button"
                onClick={() => setDraft((prev) => ({ ...prev, operation: "forward" }))}
                className={`py-1.5 text-xs font-medium rounded-md transition-colors ${
                  draft.operation === "forward"
                    ? "bg-background text-foreground shadow-xs"
                    : "text-muted-foreground hover:text-foreground"
                }`}
              >
                Forward L&#123;x(t)&#125;
              </button>
              <button
                type="button"
                onClick={() => setDraft((prev) => ({ ...prev, operation: "inverse" }))}
                className={`py-1.5 text-xs font-medium rounded-md transition-colors ${
                  draft.operation === "inverse"
                    ? "bg-background text-foreground shadow-xs"
                    : "text-muted-foreground hover:text-foreground"
                }`}
              >
                Inverse L⁻¹&#123;X(s)&#125;
              </button>
            </div>

            {draft.operation === "forward" ? (
              <div className="space-y-3 rounded-lg border border-border p-3 bg-muted/20">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-semibold">Time-Domain Signal x(t)</span>
                  <div className="inline-flex rounded-md border border-border bg-background p-0.5 text-[11px]">
                    <button
                      type="button"
                      onClick={() => setDraft((prev) => ({ ...prev, fwdKind: "expression" }))}
                      className={`px-2 py-0.5 rounded-sm ${
                        draft.fwdKind === "expression"
                          ? "bg-primary text-primary-foreground font-medium"
                          : "text-muted-foreground"
                      }`}
                    >
                      Expression
                    </button>
                    <button
                      type="button"
                      onClick={() => setDraft((prev) => ({ ...prev, fwdKind: "preset" }))}
                      className={`px-2 py-0.5 rounded-sm ${
                        draft.fwdKind === "preset"
                          ? "bg-primary text-primary-foreground font-medium"
                          : "text-muted-foreground"
                      }`}
                    >
                      Preset
                    </button>
                  </div>
                </div>

                {draft.fwdKind === "expression" ? (
                  <div className="space-y-1.5">
                    <Input
                      value={draft.fwdExpression}
                      onChange={(e) =>
                        setDraft((prev) => ({ ...prev, fwdExpression: e.target.value }))
                      }
                      placeholder="e.g. exp(-2*t) * cos(4*t) * u(t)"
                      className="h-9 text-xs font-mono"
                    />
                    <p className="text-[10px] text-muted-foreground">
                      Supports <code className="font-mono">u(t)</code>,{" "}
                      <code className="font-mono">ramp(t)</code>,{" "}
                      <code className="font-mono">delta(t)</code>,{" "}
                      <code className="font-mono">exp</code>, trig & polynomials in{" "}
                      <code className="font-mono">t</code>.
                    </p>
                  </div>
                ) : (
                  <div className="space-y-2.5">
                    <select
                      value={draft.fwdPreset}
                      onChange={(e) =>
                        setDraft((prev) => ({
                          ...prev,
                          fwdPreset: e.target.value as LaplaceForwardPreset,
                        }))
                      }
                      className="w-full h-9 rounded-md border border-input bg-background px-2.5 text-xs"
                    >
                      {FORWARD_PRESETS.map((p) => (
                        <option key={p.id} value={p.id}>
                          {p.label}
                        </option>
                      ))}
                    </select>
                    <div className="grid grid-cols-2 gap-2">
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
                          Shift t₀ ≥ 0
                        </label>
                        <Input
                          value={draft.shift}
                          onChange={(e) =>
                            setDraft((prev) => ({ ...prev, shift: e.target.value }))
                          }
                          className="h-8 text-xs font-mono"
                        />
                      </div>
                      {(draft.fwdPreset === "exp_decay" ||
                        draft.fwdPreset === "damped_sine" ||
                        draft.fwdPreset === "damped_cosine") && (
                        <div>
                          <label className="block text-[11px] text-muted-foreground mb-1">
                            Decay a
                          </label>
                          <Input
                            value={draft.decay}
                            onChange={(e) =>
                              setDraft((prev) => ({ ...prev, decay: e.target.value }))
                            }
                            className="h-8 text-xs font-mono"
                          />
                        </div>
                      )}
                      {(draft.fwdPreset === "damped_sine" ||
                        draft.fwdPreset === "damped_cosine") && (
                        <div>
                          <label className="block text-[11px] text-muted-foreground mb-1">
                            Frequency ω
                          </label>
                          <Input
                            value={draft.omega}
                            onChange={(e) =>
                              setDraft((prev) => ({ ...prev, omega: e.target.value }))
                            }
                            className="h-8 text-xs font-mono"
                          />
                        </div>
                      )}
                    </div>
                  </div>
                )}
              </div>
            ) : (
              <div className="space-y-3 rounded-lg border border-border p-3 bg-muted/20">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-semibold">s-Domain Expression X(s)</span>
                  <div className="inline-flex rounded-md border border-border bg-background p-0.5 text-[11px]">
                    <button
                      type="button"
                      onClick={() => setDraft((prev) => ({ ...prev, invKind: "expression" }))}
                      className={`px-2 py-0.5 rounded-sm ${
                        draft.invKind === "expression"
                          ? "bg-primary text-primary-foreground font-medium"
                          : "text-muted-foreground"
                      }`}
                    >
                      Expression
                    </button>
                    <button
                      type="button"
                      onClick={() => setDraft((prev) => ({ ...prev, invKind: "rational" }))}
                      className={`px-2 py-0.5 rounded-sm ${
                        draft.invKind === "rational"
                          ? "bg-primary text-primary-foreground font-medium"
                          : "text-muted-foreground"
                      }`}
                    >
                      Num / Den
                    </button>
                  </div>
                </div>

                {draft.invKind === "expression" ? (
                  <div className="space-y-1.5">
                    <Input
                      value={draft.invExpression}
                      onChange={(e) =>
                        setDraft((prev) => ({ ...prev, invExpression: e.target.value }))
                      }
                      placeholder="e.g. (2*s + 5) / (s**2 + 4*s + 13)"
                      className="h-9 text-xs font-mono"
                    />
                    <p className="text-[10px] text-muted-foreground">
                      Supports rational functions & <code className="font-mono">exp(-tau*s)</code>{" "}
                      delays in <code className="font-mono">s</code>.
                    </p>
                  </div>
                ) : (
                  <div className="space-y-2">
                    <div>
                      <label className="block text-[11px] text-muted-foreground mb-1">
                        Numerator Coefficients (descending powers of s)
                      </label>
                      <Input
                        value={draft.numeratorText}
                        onChange={(e) =>
                          setDraft((prev) => ({ ...prev, numeratorText: e.target.value }))
                        }
                        className="h-8 text-xs font-mono"
                      />
                    </div>
                    <div>
                      <label className="block text-[11px] text-muted-foreground mb-1">
                        Denominator Coefficients (descending powers of s)
                      </label>
                      <Input
                        value={draft.denominatorText}
                        onChange={(e) =>
                          setDraft((prev) => ({ ...prev, denominatorText: e.target.value }))
                        }
                        className="h-8 text-xs font-mono"
                      />
                    </div>
                    <div className="w-1/2">
                      <label className="block text-[11px] text-muted-foreground mb-1">
                        Delay τ ≥ 0 (e^(-τs))
                      </label>
                      <Input
                        value={draft.delay}
                        onChange={(e) =>
                          setDraft((prev) => ({ ...prev, delay: e.target.value }))
                        }
                        className="h-8 text-xs font-mono"
                      />
                    </div>
                  </div>
                )}
              </div>
            )}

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
                  t_end (s)
                </label>
                <Input
                  value={draft.tEnd}
                  onChange={(e) => setDraft((prev) => ({ ...prev, tEnd: e.target.value }))}
                  className="h-8 text-xs font-mono"
                />
              </div>
              <div>
                <label className="block text-[11px] text-muted-foreground mb-1">
                  Plot Points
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
                {loading ? "Transforming..." : "Calculate Laplace"}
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

          <LaplaceResultsTable results={results} tables={tables} />

          <Card>
            <CardHeader className="pb-2">
              <CardTitle className="text-base">Time-Domain Signal Plot x(t)</CardTitle>
              <CardDescription className="text-xs">
                Causal time-domain waveform over [t_start, t_end].
              </CardDescription>
            </CardHeader>
            <CardContent>
              <LaplacePlot plotData={plotData} />
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
};

