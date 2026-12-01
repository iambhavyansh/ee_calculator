import React from "react";
import { Activity, Info, Play, RotateCcw } from "lucide-react";
import { usePoleZeroCalculation } from "./hooks/usePoleZeroCalculation";
import { SystemInputForm } from "@/features/control/components/SystemInputForm";
import { PoleZeroPlot } from "./components/PoleZeroPlot";
import { PoleZeroResultsTable } from "./components/PoleZeroResultsTable";
import { ErrorBanner } from "@/components/feedback/ErrorBanner";
import { WarningBanner } from "@/components/feedback/WarningBanner";
import { Card, CardHeader, CardTitle, CardDescription, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";

export const PoleZeroPage: React.FC = () => {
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
    loading,
    results,
    plotData,
    tables,
    warnings,
    generalError,
    fieldErrors,
    handleCalculate,
    handleReset,
  } = usePoleZeroCalculation();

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
            Pole-Zero Plot Calculator
          </h1>
          <p className="text-xs sm:text-sm text-muted-foreground mt-0.5">
            Pole-zero map in the s-plane or z-plane with stability classification, damping ratios, and natural frequencies.
          </p>
        </div>
      </div>

      {/* Main 2-Column Desktop Layout */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        {/* Left Column: Input Form (Cards) */}
        <div className="lg:col-span-5 space-y-6">
          <Card className="border-border bg-card shadow-xs">
            <CardHeader className="pb-4">
              <CardTitle className="text-base font-bold flex items-center gap-2">
                <span>System Parameters</span>
              </CardTitle>
              <CardDescription className="text-xs">
                Enter your SISO transfer function or state-space model below.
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

              {/* Primary Actions: Calculate & Reset */}
              <div className="flex items-center gap-3 pt-2 border-t border-border">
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
                  <span>{loading ? "Calculating..." : "Calculate Pole-Zero"}</span>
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
            </CardContent>
          </Card>

          {/* Quick Help Tip */}
          <div className="rounded-lg border border-border/60 bg-muted/20 p-3.5 flex items-start gap-2.5 text-xs text-muted-foreground">
            <Info className="h-4 w-4 shrink-0 text-primary mt-0.5" />
            <p className="leading-relaxed">
              <strong>Tip:</strong> Poles are marked with <code className="font-mono font-bold text-primary">×</code> and zeros with <code className="font-mono font-bold text-cyan-500">○</code>. Continuous systems are stable when all poles lie left of the <code className="font-mono">jω</code>-axis; discrete systems are stable inside the unit circle (<code className="font-mono">|z| &lt; 1</code>).
            </p>
          </div>
        </div>

        {/* Right Column: Warnings, Plot, and Results */}
        <div className="lg:col-span-7 space-y-6">
          {/* General API error banner */}
          {generalError && <ErrorBanner message={generalError} />}

          {/* Warnings Banner */}
          <WarningBanner warnings={warnings} />

          {/* Plot Card */}
          <Card className="border-border bg-card shadow-xs overflow-hidden">
            <CardHeader className="pb-2 flex flex-row items-center justify-between">
              <div>
                <CardTitle className="text-base font-bold">Interactive Pole-Zero Map</CardTitle>
                <CardDescription className="text-xs">
                  Hover to inspect Real and Imaginary coordinates on the complex plane.
                </CardDescription>
              </div>
            </CardHeader>
            <CardContent className="pt-2">
              <PoleZeroPlot plotData={plotData} />
            </CardContent>
          </Card>

          {/* Analytical Results Card */}
          {results && (
            <Card className="border-border bg-card shadow-xs">
              <CardHeader className="pb-3">
                <CardTitle className="text-base font-bold">Stability Classification & Root Analysis</CardTitle>
                <CardDescription className="text-xs">
                  Poles, zeros, multiplicities, damping ratios (ζ), and natural frequencies (ωn).
                </CardDescription>
              </CardHeader>
              <CardContent>
                <PoleZeroResultsTable results={results} tables={tables} />
              </CardContent>
            </Card>
          )}
        </div>
      </div>
    </div>
  );
};

