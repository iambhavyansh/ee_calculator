import React, { useState } from "react";
import { Activity, Play, RefreshCw, RotateCcw } from "lucide-react";
import { ZForwardPreset } from "@/api/types";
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
import { ZTransformPlot } from "./components/ZTransformPlot";
import { ZTransformResultsTable } from "./components/ZTransformResultsTable";
import { useZTransformCalculation } from "./hooks/useZTransformCalculation";

const Z_PRESETS: { id: ZForwardPreset; label: string }[] = [
  { id: "damped_cosine", label: "Damped Cosine aⁿ cos(ω₀n) u[n]" },
  { id: "damped_sine", label: "Damped Sine aⁿ sin(ω₀n) u[n]" },
  { id: "exponential", label: "Exponential aⁿ u[n]" },
  { id: "step", label: "Unit Step u[n]" },
  { id: "shifted_step", label: "Shifted Step u[n - n₀]" },
  { id: "ramp", label: "Ramp (n - n₀) u[n - n₀]" },
  { id: "impulse", label: "Unit Impulse δ[n - n₀]" },
];

export const ZTransformPage: React.FC = () => {
  const [plotTab, setPlotTab] = useState<"sequence" | "pole_zero">("sequence");

  const {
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
  } = useZTransformCalculation();

  return (
    <div className="container max-w-7xl py-6 space-y-6">
      <div className="space-y-1">
        <div className="flex items-center gap-2.5 flex-wrap">
          <Activity className="h-5 w-5 text-primary" />
          <h1 className="text-2xl font-bold tracking-tight">Z-Transform</h1>
          <Badge variant="secondary">Sync · Discrete</Badge>
        </div>
        <p className="text-sm text-muted-foreground">
          Compute unilateral forward (<code className="font-mono text-xs">Z&#123;x[n]&#125;</code>)
          and inverse (<code className="font-mono text-xs">Z⁻¹&#123;X(z)&#125;</code>) Z-transforms
          with ROC, partial fractions, unit-circle stability, and causal stem response.
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        <Card className="lg:col-span-5">
          <CardHeader className="pb-4">
            <CardTitle className="text-base">Transform Input</CardTitle>
            <CardDescription className="text-xs">
              Select direction and enter expression, sequence, or z-domain rational form.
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
                Forward Z&#123;x[n]&#125;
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
                Inverse Z⁻¹&#123;X(z)&#125;
              </button>
            </div>

            {draft.operation === "forward" ? (
              <div className="space-y-3 rounded-lg border border-border p-3 bg-muted/20">
                <div className="flex items-center justify-between gap-2">
                  <span className="text-xs font-semibold">Sequence x[n]</span>
                  <div className="inline-flex rounded-md border border-border bg-background p-0.5 text-[11px]">
                    {(["expression", "preset", "sequence"] as const).map((k) => (
                      <button
                        key={k}
                        type="button"
                        onClick={() => setDraft((prev) => ({ ...prev, fwdKind: k }))}
                        className={`px-2 py-0.5 rounded-sm capitalize ${
                          draft.fwdKind === k
                            ? "bg-primary text-primary-foreground font-medium"
                            : "text-muted-foreground"
                        }`}
                      >
                        {k}
                      </button>
                    ))}
                  </div>
                </div>

                {draft.fwdKind === "expression" && (
                  <div className="space-y-1.5">
                    <Input
                      value={draft.fwdExpression}
                      onChange={(e) =>
                        setDraft((prev) => ({ ...prev, fwdExpression: e.target.value }))
                      }
                      placeholder="e.g. (0.5)**n * cos(pi*n/3) * u(n)"
                      className="h-9 text-xs font-mono"
                    />
                    <p className="text-[10px] text-muted-foreground">
                      Supports <code className="font-mono">u(n)</code>,{" "}
                      <code className="font-mono">delta(n)</code>,{" "}
                      <code className="font-mono">a**n</code>, <code className="font-mono">cos</code>/
                      <code className="font-mono">sin</code> in <code className="font-mono">n</code>.
                    </p>
                  </div>
                )}

                {draft.fwdKind === "preset" && (
                  <div className="space-y-2.5">
                    <select
                      value={draft.fwdPreset}
                      onChange={(e) =>
                        setDraft((prev) => ({
                          ...prev,
                          fwdPreset: e.target.value as ZForwardPreset,
                        }))
                      }
                      className="w-full h-9 rounded-md border border-input bg-background px-2.5 text-xs"
                    >
                      {Z_PRESETS.map((p) => (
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
                          Shift n₀ ≥ 0
                        </label>
                        <Input
                          value={draft.shift}
                          onChange={(e) =>
                            setDraft((prev) => ({ ...prev, shift: e.target.value }))
                          }
                          className="h-8 text-xs font-mono"
                        />
                      </div>
                      {(draft.fwdPreset === "exponential" ||
                        draft.fwdPreset === "damped_sine" ||
                        draft.fwdPreset === "damped_cosine") && (
                        <div>
                          <label className="block text-[11px] text-muted-foreground mb-1">
                            Base a
                          </label>
                          <Input
                            value={draft.base}
                            onChange={(e) =>
                              setDraft((prev) => ({ ...prev, base: e.target.value }))
                            }
                            className="h-8 text-xs font-mono"
                          />
                        </div>
                      )}
                      {(draft.fwdPreset === "damped_sine" ||
                        draft.fwdPreset === "damped_cosine") && (
                        <div>
                          <label className="block text-[11px] text-muted-foreground mb-1">
                            ω₀ (rad/sample)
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

                {draft.fwdKind === "sequence" && (
                  <div className="space-y-2">
                    <div>
                      <label className="block text-[11px] text-muted-foreground mb-1">
                        Values (comma or space separated)
                      </label>
                      <Input
                        value={draft.sequenceValuesText}
                        onChange={(e) =>
                          setDraft((prev) => ({ ...prev, sequenceValuesText: e.target.value }))
                        }
                        className="h-8 text-xs font-mono"
                      />
                    </div>
                    <div className="w-1/2">
                      <label className="block text-[11px] text-muted-foreground mb-1">
                        Start index n₀
                      </label>
                      <Input
                        value={draft.sequenceStartIndex}
                        onChange={(e) =>
                          setDraft((prev) => ({ ...prev, sequenceStartIndex: e.target.value }))
                        }
                        className="h-8 text-xs font-mono"
                      />
                    </div>
                  </div>
                )}
              </div>
            ) : (
              <div className="space-y-3 rounded-lg border border-border p-3 bg-muted/20">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-semibold">z-Domain X(z)</span>
                  <div className="inline-flex rounded-md border border-border bg-background p-0.5 text-[11px]">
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
                  </div>
                </div>

                {draft.invKind === "expression" ? (
                  <div className="space-y-1.5">
                    <Input
                      value={draft.invExpression}
                      onChange={(e) =>
                        setDraft((prev) => ({ ...prev, invExpression: e.target.value }))
                      }
                      placeholder="e.g. z * (z - 0.5) / (z**2 - 1.2*z + 0.5)"
                      className="h-9 text-xs font-mono"
                    />
                    <p className="text-[10px] text-muted-foreground">
                      Enter a rational expression in <code className="font-mono">z</code> (supports{" "}
                      <code className="font-mono">z**-1</code> delays).
                    </p>
                  </div>
                ) : (
                  <div className="space-y-2.5">
                    <div className="flex items-center gap-2 text-[11px]">
                      <span className="text-muted-foreground">Powers:</span>
                      {(["z_inv", "z"] as const).map((conv) => (
                        <button
                          key={conv}
                          type="button"
                          onClick={() => setDraft((prev) => ({ ...prev, convention: conv }))}
                          className={`px-2 py-0.5 rounded border text-xs font-mono ${
                            draft.convention === conv
                              ? "border-primary bg-primary/10 text-primary font-medium"
                              : "border-border text-muted-foreground"
                          }`}
                        >
                          {conv === "z_inv" ? "z⁻ᵏ (DSP)" : "Descending z"}
                        </button>
                      ))}
                    </div>
                    <div>
                      <label className="block text-[11px] text-muted-foreground mb-1">
                        Numerator Coefficients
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
                        Denominator Coefficients
                      </label>
                      <Input
                        value={draft.denominatorText}
                        onChange={(e) =>
                          setDraft((prev) => ({ ...prev, denominatorText: e.target.value }))
                        }
                        className="h-8 text-xs font-mono"
                      />
                    </div>
                  </div>
                )}
              </div>
            )}

            <div className="w-1/2">
              <label className="block text-[11px] text-muted-foreground mb-1">
                Sample Horizon n_end (5–200)
              </label>
              <Input
                value={draft.nEnd}
                onChange={(e) => setDraft((prev) => ({ ...prev, nEnd: e.target.value }))}
                className="h-8 text-xs font-mono"
              />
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
                {loading ? "Computing..." : "Calculate Z-Transform"}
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

          <ZTransformResultsTable results={results} tables={tables} />

          <Card>
            <CardHeader className="pb-2 flex flex-row items-center justify-between gap-2">
              <div>
                <CardTitle className="text-base">
                  {plotTab === "sequence"
                    ? "Discrete Sequence x[n]"
                    : "z-Plane Pole-Zero & Unit Circle"}
                </CardTitle>
                <CardDescription className="text-xs">
                  Inspect causal sequence samples or pole/zero locations relative to the unit circle.
                </CardDescription>
              </div>
              <div className="inline-flex rounded-md border border-border bg-muted/40 p-0.5 text-xs shrink-0">
                <button
                  type="button"
                  onClick={() => setPlotTab("sequence")}
                  className={`px-2.5 py-1 rounded-sm transition-colors ${
                    plotTab === "sequence"
                      ? "bg-background font-medium shadow-xs"
                      : "text-muted-foreground hover:text-foreground"
                  }`}
                >
                  Sequence x[n]
                </button>
                <button
                  type="button"
                  onClick={() => setPlotTab("pole_zero")}
                  className={`px-2.5 py-1 rounded-sm transition-colors ${
                    plotTab === "pole_zero"
                      ? "bg-background font-medium shadow-xs"
                      : "text-muted-foreground hover:text-foreground"
                  }`}
                >
                  z-Plane
                </button>
              </div>
            </CardHeader>
            <CardContent>
              <ZTransformPlot
                sequence={sequencePlot}
                poleZero={poleZeroPlot}
                activeTab={plotTab}
              />
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
};
