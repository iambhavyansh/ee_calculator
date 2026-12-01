import React from "react";
import { Activity, Info, Play, RotateCcw } from "lucide-react";
import { useStateSpaceToTfCalculation } from "./hooks/useStateSpaceToTfCalculation";
import { SystemInputForm } from "@/features/control/components/SystemInputForm";
import { StateSpaceToTfResults } from "./components/StateSpaceToTfResults";
import { ErrorBanner } from "@/components/feedback/ErrorBanner";
import { WarningBanner } from "@/components/feedback/WarningBanner";
import { Card, CardHeader, CardTitle, CardDescription, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";

export const StateSpaceToTfPage: React.FC = () => {
  const {
    domain,
    setDomain,
    dt,
    setDt,
    ssN,
    handleSsDimensionChange,
    ssA,
    ssB,
    ssC,
    ssD,
    setSsMatrices,
    loading,
    results,
    warnings,
    generalError,
    fieldErrors,
    handleCalculate,
    handleReset,
  } = useStateSpaceToTfCalculation();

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
            <Badge variant="secondary" className="text-[10px] font-mono">
              STATE SPACE (A, B, C, D)
            </Badge>
          </div>
          <h1 className="text-2xl sm:text-3xl font-extrabold tracking-tight text-foreground">
            State Space to Transfer Function
          </h1>
          <p className="text-xs sm:text-sm text-muted-foreground mt-0.5">
            Convert SISO state-space matrices into minimal transfer function polynomials with hidden-mode cancellation checks.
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
                <span>State-Space Model</span>
              </CardTitle>
              <CardDescription className="text-xs">
                Enter matrices A, B, C, D for your continuous or discrete SISO system.
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <SystemInputForm
                systemType="ss"
                onSystemTypeChange={() => {}}
                allowedSystemTypes={["ss"]}
                domain={domain}
                onDomainChange={setDomain}
                dt={dt}
                onDtChange={setDt}
                numerator={[1]}
                denominator={[1, 1]}
                onNumeratorChange={() => {}}
                onDenominatorChange={() => {}}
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
                  <span>{loading ? "Converting..." : "Convert to Transfer Function"}</span>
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
              <strong>Tip:</strong> Evaluates <code className="font-mono">G(s) = C(sI - A)⁻¹B + D</code> (or <code className="font-mono">G(z)</code> for discrete). Any uncontrollable or unobservable modes cancelled during minimal realization are flagged in warnings.
            </p>
          </div>
        </div>

        {/* Right Column: Warnings and Converted Transfer Function */}
        <div className="lg:col-span-7 space-y-6">
          {generalError && <ErrorBanner message={generalError} />}

          <WarningBanner warnings={warnings} />

          <Card className="border-border bg-card shadow-xs">
            <CardHeader className="pb-3">
              <CardTitle className="text-base font-bold">
                Transfer Function Output
              </CardTitle>
              <CardDescription className="text-xs">
                Minimal polynomial ratio, symbolic expression, poles, zeros, and hidden modes.
              </CardDescription>
            </CardHeader>
            <CardContent>
              {!results ? (
                <div className="h-[300px] flex items-center justify-center text-center text-muted-foreground text-xs">
                  <div className="space-y-1">
                    <p className="font-semibold">No transfer function computed yet</p>
                    <p>Enter state-space matrices and click Convert to Transfer Function.</p>
                  </div>
                </div>
              ) : (
                <StateSpaceToTfResults results={results} />
              )}
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
};

