import React, { useState } from "react";
import { Activity, ChevronDown, ChevronUp, Info, Play, RotateCcw, Settings2 } from "lucide-react";
import { useRootLocusCalculation } from "./hooks/useRootLocusCalculation";
import { SystemInputForm } from "@/features/control/components/SystemInputForm";
import { RootLocusPlot } from "./components/RootLocusPlot";
import { RootLocusResultsTable } from "./components/RootLocusResultsTable";
import { ErrorBanner } from "@/components/feedback/ErrorBanner";
import { WarningBanner } from "@/components/feedback/WarningBanner";
import { Card, CardHeader, CardTitle, CardDescription, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";

export const RootLocusPage: React.FC = () => {
  const [optionsOpen, setOptionsOpen] = useState(false);

  const {
    systemType,
    setSystemType,
    domain,
    setDomain,
    dt,
    setDt,
    numerator,
    setNumerator,
    denominator,
    setDenominator,
    ssN,
    handleSsDimensionChange,
    ssA,
    ssB,
    ssC,
    ssD,
    setSsMatrices,
    gainStart,
    setGainStart,
    gainEnd,
    setGainEnd,
    numPoints,
    setNumPoints,
    loading,
    results,
    plotData,
    warnings,
    generalError,
    fieldErrors,
    handleCalculate,
    handleReset,
  } = useRootLocusCalculation();

  return (
    <div className="w-full max-w-[1700px] mx-auto px-4 sm:px-6 lg:px-8 py-6 space-y-6">
      {/* Page Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b pb-4">
        <div>
          <div className="flex items-center gap-2 mb-1">
            <span className="text-xs font-semibold uppercase tracking-wider text-muted-foreground flex items-center gap-1.5">
              <Activity className="h-3.5 w-3.5 text-primary" />
              Control Systems
            </span>
            <Badge variant="outline" className="text-[10px] font-mono">
              SYNC
            </Badge>
          </div>
          <h1 className="text-2xl sm:text-3xl font-extrabold tracking-tight text-foreground">
            Root Locus Calculator
          </h1>
          <p className="text-xs sm:text-sm text-muted-foreground mt-0.5">
            Closed-loop pole trajectories as gain K varies (1 + K·G = 0), asymptotes, breakaway points, and stability crossings.
          </p>
        </div>
      </div>

      {/* Main 2-Column Desktop Layout */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        {/* Left Column: Input Form */}
        <div className="lg:col-span-5 space-y-6">
          <Card className="border-border bg-card shadow-xs">
            <CardHeader className="pb-4">
              <CardTitle className="text-base font-bold flex items-center gap-2">
                <span>System Parameters</span>
              </CardTitle>
              <CardDescription className="text-xs">
                Enter your open-loop SISO transfer function or state-space model below.
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <SystemInputForm
                systemType={systemType}
                onSystemTypeChange={setSystemType}
                domain={domain}
                onDomainChange={setDomain}
                dt={dt}
                onDtChange={setDt}
                numerator={numerator}
                denominator={denominator}
                onNumeratorChange={setNumerator}
                onDenominatorChange={setDenominator}
                ssN={ssN}
                onSsNChange={handleSsDimensionChange}
                ssA={ssA}
                ssB={ssB}
                ssC={ssC}
                ssD={ssD}
                onSsChange={setSsMatrices}
                errors={fieldErrors}
              />

              {/* Collapsible Gain Range Options */}
              <div className="space-y-3 pt-2">
                <button
                  type="button"
                  onClick={() => setOptionsOpen(!optionsOpen)}
                  className="flex items-center justify-between w-full py-2 text-xs font-semibold text-muted-foreground hover:text-foreground transition-colors border-t border-border"
                >
                  <span className="flex items-center gap-1.5">
                    <Settings2 className="h-3.5 w-3.5" />
                    Advanced Gain Options
                  </span>
                  {optionsOpen ? (
                    <ChevronUp className="h-4 w-4" />
                  ) : (
                    <ChevronDown className="h-4 w-4" />
                  )}
                </button>

                {optionsOpen && (
                  <div className="space-y-3 p-4 rounded-lg border bg-muted/20 animate-in fade-in-50">
                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                      <div className="space-y-1">
                        <label className="text-[11px] font-semibold text-foreground flex items-center justify-between">
                          <span>Start Gain (K_min)</span>
                          {fieldErrors.gain_start && (
                            <span className="text-destructive text-[10px]">
                              {fieldErrors.gain_start}
                            </span>
                          )}
                        </label>
                        <Input
                          type="number"
                          step="any"
                          min="0"
                          placeholder="Auto (0)"
                          value={gainStart}
                          onChange={(e) => setGainStart(e.target.value)}
                          className="h-8 text-xs font-mono"
                        />
                      </div>

                      <div className="space-y-1">
                        <label className="text-[11px] font-semibold text-foreground flex items-center justify-between">
                          <span>End Gain (K_max)</span>
                          {fieldErrors.gain_end && (
                            <span className="text-destructive text-[10px]">
                              {fieldErrors.gain_end}
                            </span>
                          )}
                        </label>
                        <Input
                          type="number"
                          step="any"
                          placeholder="Auto (default)"
                          value={gainEnd}
                          onChange={(e) => setGainEnd(e.target.value)}
                          className="h-8 text-xs font-mono"
                        />
                      </div>
                    </div>

                    <div className="space-y-1">
                      <div className="flex items-center justify-between">
                        <label className="text-[11px] font-semibold text-foreground">
                          Gain Samples (10 – 5000)
                        </label>
                        {fieldErrors.num_points && (
                          <span className="text-destructive text-[10px]">
                            {fieldErrors.num_points}
                          </span>
                        )}
                      </div>
                      <Input
                        type="number"
                        min="10"
                        max="5000"
                        placeholder="Auto (adaptive)"
                        value={numPoints}
                        onChange={(e) => setNumPoints(e.target.value)}
                        className="h-8 text-xs font-mono"
                      />
                    </div>
                  </div>
                )}

                {/* Primary Actions */}
                <div className="flex items-center gap-3 pt-2">
                  <Button
                    type="button"
                    onClick={handleCalculate}
                    disabled={loading}
                    className="flex-1 font-semibold flex items-center justify-center gap-2 shadow-xs"
                  >
                    {loading ? (
                      <div className="h-4 w-4 rounded-full border-2 border-primary-foreground border-t-transparent animate-spin" />
                    ) : (
                      <Play className="h-4 w-4 fill-current" />
                    )}
                    <span>{loading ? "Calculating..." : "Calculate Root Locus"}</span>
                  </Button>

                  <Button
                    type="button"
                    variant="outline"
                    onClick={handleReset}
                    disabled={loading}
                    className="flex items-center gap-1.5"
                    title="Reset to defaults"
                  >
                    <RotateCcw className="h-3.5 w-3.5" />
                    <span>Reset</span>
                  </Button>
                </div>
              </div>
            </CardContent>
          </Card>

          {/* Quick Help Tip */}
          <div className="rounded-lg border border-border/60 bg-muted/20 p-3.5 flex items-start gap-2.5 text-xs text-muted-foreground">
            <Info className="h-4 w-4 shrink-0 text-primary mt-0.5" />
            <p className="leading-relaxed">
              <strong>Tip:</strong> Hover along any branch to inspect closed-loop pole locations and gain <code className="font-mono font-bold">K</code>. Gold diamonds mark breakaway/break-in points, and green stars mark stability-boundary crossings.
            </p>
          </div>
        </div>

        {/* Right Column: Warnings, Plot, and Results */}
        <div className="lg:col-span-7 space-y-6">
          {generalError && <ErrorBanner message={generalError} />}

          <WarningBanner warnings={warnings} />

          <Card className="border-border bg-card shadow-xs overflow-hidden">
            <CardHeader className="pb-2 flex flex-row items-center justify-between">
              <div>
                <CardTitle className="text-base font-bold">Interactive Root Locus Plot</CardTitle>
                <CardDescription className="text-xs">
                  Closed-loop pole trajectories for K ≥ 0 with asymptotes and critical crossings.
                </CardDescription>
              </div>
            </CardHeader>
            <CardContent className="pt-2">
              <RootLocusPlot plotData={plotData} />
            </CardContent>
          </Card>

          {results && (
            <Card className="border-border bg-card shadow-xs">
              <CardHeader className="pb-3">
                <CardTitle className="text-base font-bold">Root Locus Analysis</CardTitle>
                <CardDescription className="text-xs">
                  Asymptotes, breakaway/break-in points, boundary crossings, and open-loop roots.
                </CardDescription>
              </CardHeader>
              <CardContent>
                <RootLocusResultsTable results={results} />
              </CardContent>
            </Card>
          )}
        </div>
      </div>
    </div>
  );
};

