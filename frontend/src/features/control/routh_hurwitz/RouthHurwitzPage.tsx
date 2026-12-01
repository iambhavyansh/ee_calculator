import React from "react";
import { Activity, Info, Play, RotateCcw } from "lucide-react";
import { useRouthHurwitzCalculation } from "./hooks/useRouthHurwitzCalculation";
import { SystemInputForm } from "@/features/control/components/SystemInputForm";
import { RouthHurwitzResults } from "./components/RouthHurwitzResults";
import { ErrorBanner } from "@/components/feedback/ErrorBanner";
import { WarningBanner } from "@/components/feedback/WarningBanner";
import { Card, CardHeader, CardTitle, CardDescription, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";

export const RouthHurwitzPage: React.FC = () => {
  const {
    systemType,
    setSystemType,
    characteristicTarget,
    setCharacteristicTarget,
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
    tables,
    warnings,
    generalError,
    fieldErrors,
    handleCalculate,
    handleReset,
  } = useRouthHurwitzCalculation();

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
              CONTINUOUS (s) ONLY
            </Badge>
          </div>
          <h1 className="text-2xl sm:text-3xl font-extrabold tracking-tight text-foreground">
            Routh-Hurwitz Stability Calculator
          </h1>
          <p className="text-xs sm:text-sm text-muted-foreground mt-0.5">
            Routh array tabulation, first-column sign changes, RHP root counts, and special-case handling.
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
                Enter your continuous-time SISO transfer function or state-space model below.
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <SystemInputForm
                systemType={systemType}
                onSystemTypeChange={setSystemType}
                domain="continuous"
                onDomainChange={() => {}}
                dt={null}
                onDtChange={() => {}}
                allowDiscrete={false}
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

              {/* Characteristic Polynomial Target Selector */}
              <div className="space-y-1.5 pt-2 border-t border-border">
                <label className="text-xs font-semibold text-foreground">
                  Characteristic Polynomial Target
                </label>
                <div className="flex rounded-md border p-1 bg-muted/40 h-10 items-center">
                  <button
                    type="button"
                    onClick={() => setCharacteristicTarget("denominator")}
                    className={`flex-1 h-8 flex items-center justify-center rounded px-2 text-xs font-medium whitespace-nowrap transition-colors ${
                      characteristicTarget === "denominator"
                        ? "bg-background text-foreground shadow-xs font-semibold"
                        : "text-muted-foreground hover:text-foreground"
                    }`}
                  >
                    Open-Loop D(s) = 0
                  </button>
                  <button
                    type="button"
                    onClick={() => setCharacteristicTarget("closed_loop")}
                    className={`flex-1 h-8 flex items-center justify-center rounded px-2 text-xs font-medium whitespace-nowrap transition-colors ${
                      characteristicTarget === "closed_loop"
                        ? "bg-background text-foreground shadow-xs font-semibold"
                        : "text-muted-foreground hover:text-foreground"
                    }`}
                  >
                    Closed-Loop D(s) + N(s) = 0
                  </button>
                </div>
              </div>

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
                  <span>{loading ? "Calculating..." : "Calculate Routh-Hurwitz"}</span>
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
              <strong>Tip:</strong> To test an arbitrary polynomial <code className="font-mono">P(s) = 0</code> directly, keep Numerator as <code className="font-mono">[1]</code>, enter <code className="font-mono">P(s)</code> in Denominator, and select <strong>Open-Loop D(s) = 0</strong>.
            </p>
          </div>
        </div>

        {/* Right Column: Warnings and Routh Array Results */}
        <div className="lg:col-span-7 space-y-6">
          {generalError && <ErrorBanner message={generalError} />}

          <WarningBanner warnings={warnings} />

          <Card className="border-border bg-card shadow-xs">
            <CardHeader className="pb-3">
              <CardTitle className="text-base font-bold">
                Routh Array & Stability Analysis
              </CardTitle>
              <CardDescription className="text-xs">
                First-column sign changes equal the number of right-half-plane roots.
              </CardDescription>
            </CardHeader>
            <CardContent>
              {!results ? (
                <div className="h-[300px] flex items-center justify-center text-center text-muted-foreground text-xs">
                  <div className="space-y-1">
                    <p className="font-semibold">No Routh array computed yet</p>
                    <p>Enter a continuous-time system and click Calculate Routh-Hurwitz.</p>
                  </div>
                </div>
              ) : (
                <RouthHurwitzResults results={results} tables={tables} />
              )}
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
};

