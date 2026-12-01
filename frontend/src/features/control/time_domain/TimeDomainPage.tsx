import React, { useState } from "react";
import { Activity, ChevronDown, ChevronUp, Info, Play, RotateCcw, Settings2 } from "lucide-react";
import { useTimeDomainCalculation } from "./hooks/useTimeDomainCalculation";
import { SystemInputForm } from "@/features/control/components/SystemInputForm";
import { TimeDomainPlot } from "./components/TimeDomainPlot";
import { TimeDomainResultsTable } from "./components/TimeDomainResultsTable";
import { ErrorBanner } from "@/components/feedback/ErrorBanner";
import { WarningBanner } from "@/components/feedback/WarningBanner";
import { Card, CardHeader, CardTitle, CardDescription, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";

const SIGNAL_TYPES: { id: "step" | "impulse" | "ramp" | "sine" | "square" | "expression"; label: string }[] = [
  { id: "step", label: "Step" },
  { id: "impulse", label: "Impulse" },
  { id: "ramp", label: "Ramp" },
  { id: "sine", label: "Sine" },
  { id: "square", label: "Square" },
  { id: "expression", label: "Custom" },
];

export const TimeDomainPage: React.FC = () => {
  const [timeOptionsOpen, setTimeOptionsOpen] = useState(false);

  const {
    systemType,
    setSystemType,
    domain,
    setDomain,
    dt,
    setDt,
    loopMode,
    setLoopMode,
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
    initialState,
    setInitialState,
    inputType,
    setInputType,
    amplitude,
    setAmplitude,
    slope,
    setSlope,
    freqValue,
    setFreqValue,
    freqUnit,
    setFreqUnit,
    phaseDeg,
    setPhaseDeg,
    dutyCycle,
    setDutyCycle,
    expression,
    setExpression,
    tStart,
    setTStart,
    tEnd,
    setTEnd,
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
  } = useTimeDomainCalculation();

  const handleX0Change = (idx: number, val: number) => {
    const next = [...initialState];
    next[idx] = val;
    setInitialState(next);
  };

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
            Time-Domain Response Calculator
          </h1>
          <p className="text-xs sm:text-sm text-muted-foreground mt-0.5">
            Step, impulse, ramp, periodic, and custom SymPy expression simulation with transient &amp; steady-state metrics.
          </p>
        </div>
      </div>

      {/* Main 2-Column Desktop Layout */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        {/* Left Column: System, Signal Builder & Time Options */}
        <div className="lg:col-span-5 space-y-6">
          <Card className="border-border bg-card shadow-xs">
            <CardHeader className="pb-4">
              <CardTitle className="text-base font-bold">System &amp; Input Parameters</CardTitle>
              <CardDescription className="text-xs">
                Configure the LTI system, feedback loop, initial state, and excitation signal.
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-5">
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

              {/* Feedback Loop Configuration */}
              <div className="space-y-1.5 pt-2 border-t border-border">
                <label className="text-xs font-semibold text-foreground">Loop Configuration</label>
                <div className="flex rounded-md border p-1 bg-muted/40 h-10 items-center">
                  <button
                    type="button"
                    onClick={() => setLoopMode("open_loop")}
                    className={`flex-1 h-8 flex items-center justify-center rounded px-2 text-xs font-medium whitespace-nowrap transition-colors ${
                      loopMode === "open_loop"
                        ? "bg-background text-foreground shadow-xs font-semibold"
                        : "text-muted-foreground hover:text-foreground"
                    }`}
                  >
                    Open-Loop System
                  </button>
                  <button
                    type="button"
                    onClick={() => setLoopMode("unity_closed_loop")}
                    className={`flex-1 h-8 flex items-center justify-center rounded px-2 text-xs font-medium whitespace-nowrap transition-colors ${
                      loopMode === "unity_closed_loop"
                        ? "bg-background text-foreground shadow-xs font-semibold"
                        : "text-muted-foreground hover:text-foreground"
                    }`}
                  >
                    Unity Feedback G/(1+G)
                  </button>
                </div>
              </div>

              {/* Initial Conditions (State Space Only) */}
              <div className="space-y-2 pt-2 border-t border-border">
                <div className="flex items-center justify-between">
                  <label className="text-xs font-semibold text-foreground">
                    Initial State Vector x(0)
                  </label>
                  {fieldErrors.initial_state && (
                    <span className="text-destructive text-[10px]">
                      {fieldErrors.initial_state}
                    </span>
                  )}
                </div>
                {systemType === "tf" ? (
                  <p className="text-[11px] text-muted-foreground rounded border border-dashed p-2.5 bg-muted/20">
                    Transfer-function models start from rest (zero initial conditions). Switch to{" "}
                    <strong>State Space</strong> to specify custom initial states x(0).
                  </p>
                ) : (
                  <div className="grid grid-cols-3 sm:grid-cols-6 gap-2">
                    {initialState.map((val, idx) => (
                      <div key={idx} className="space-y-1">
                        <span className="text-[10px] font-mono text-muted-foreground block text-center">
                          x_{idx + 1}(0)
                        </span>
                        <Input
                          type="number"
                          step="any"
                          value={val}
                          onChange={(e) => handleX0Change(idx, parseFloat(e.target.value) || 0)}
                          className="h-8 text-xs font-mono text-center"
                        />
                      </div>
                    ))}
                  </div>
                )}
              </div>

              {/* Input Signal Building Blocks & Custom Expression */}
              <div className="space-y-3 pt-2 border-t border-border">
                <label className="text-xs font-semibold text-foreground block">
                  Input Signal u(t)
                </label>

                <div className="grid grid-cols-3 sm:grid-cols-6 gap-1 rounded-md border p-1 bg-muted/40">
                  {SIGNAL_TYPES.map((sig) => (
                    <button
                      key={sig.id}
                      type="button"
                      onClick={() => setInputType(sig.id)}
                      className={`h-8 rounded px-2 text-xs font-medium transition-colors ${
                        inputType === sig.id
                          ? "bg-background text-foreground shadow-xs font-semibold"
                          : "text-muted-foreground hover:text-foreground"
                      }`}
                    >
                      {sig.label}
                    </button>
                  ))}
                </div>

                {/* Per-signal parameters */}
                <div className="p-3.5 rounded-lg border bg-muted/20 space-y-3">
                  {(inputType === "step" || inputType === "impulse") && (
                    <div className="space-y-1">
                      <label className="text-[11px] font-semibold text-foreground flex items-center justify-between">
                        <span>Amplitude</span>
                        {fieldErrors["input_signal.amplitude"] && (
                          <span className="text-destructive text-[10px]">
                            {fieldErrors["input_signal.amplitude"]}
                          </span>
                        )}
                      </label>
                      <Input
                        type="number"
                        step="any"
                        value={amplitude}
                        onChange={(e) => setAmplitude(parseFloat(e.target.value) || 0)}
                        className="h-8 text-xs font-mono"
                      />
                    </div>
                  )}

                  {inputType === "ramp" && (
                    <div className="space-y-1">
                      <label className="text-[11px] font-semibold text-foreground flex items-center justify-between">
                        <span>Ramp Slope (units/s)</span>
                        {fieldErrors["input_signal.slope"] && (
                          <span className="text-destructive text-[10px]">
                            {fieldErrors["input_signal.slope"]}
                          </span>
                        )}
                      </label>
                      <Input
                        type="number"
                        step="any"
                        value={slope}
                        onChange={(e) => setSlope(parseFloat(e.target.value) || 0)}
                        className="h-8 text-xs font-mono"
                      />
                    </div>
                  )}

                  {(inputType === "sine" || inputType === "square") && (
                    <div className="space-y-3">
                      <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                        <div className="space-y-1">
                          <label className="text-[11px] font-semibold text-foreground">
                            Amplitude
                          </label>
                          <Input
                            type="number"
                            step="any"
                            value={amplitude}
                            onChange={(e) => setAmplitude(parseFloat(e.target.value) || 0)}
                            className="h-8 text-xs font-mono"
                          />
                        </div>

                        <div className="space-y-1">
                          <div className="flex items-center justify-between">
                            <label className="text-[11px] font-semibold text-foreground">
                              Frequency ({freqUnit})
                            </label>
                            <div className="flex rounded border p-0.2 bg-muted/50 text-[10px]">
                              <button
                                type="button"
                                onClick={() => setFreqUnit("rad/s")}
                                className={`px-1.5 rounded ${
                                  freqUnit === "rad/s"
                                    ? "bg-background font-semibold text-foreground"
                                    : "text-muted-foreground"
                                }`}
                              >
                                rad/s
                              </button>
                              <button
                                type="button"
                                onClick={() => setFreqUnit("Hz")}
                                className={`px-1.5 rounded ${
                                  freqUnit === "Hz"
                                    ? "bg-background font-semibold text-foreground"
                                    : "text-muted-foreground"
                                }`}
                              >
                                Hz
                              </button>
                            </div>
                          </div>
                          <Input
                            type="number"
                            step="any"
                            min="0.0001"
                            value={freqValue}
                            onChange={(e) => setFreqValue(parseFloat(e.target.value) || 1)}
                            className="h-8 text-xs font-mono"
                          />
                        </div>
                      </div>

                      {inputType === "sine" ? (
                        <div className="space-y-1">
                          <label className="text-[11px] font-semibold text-foreground">
                            Phase Shift (degrees)
                          </label>
                          <Input
                            type="number"
                            step="any"
                            value={phaseDeg}
                            onChange={(e) => setPhaseDeg(parseFloat(e.target.value) || 0)}
                            className="h-8 text-xs font-mono"
                          />
                        </div>
                      ) : (
                        <div className="space-y-1">
                          <label className="text-[11px] font-semibold text-foreground">
                            Duty Cycle (0 to 1)
                          </label>
                          <Input
                            type="number"
                            step="0.05"
                            min="0.05"
                            max="0.95"
                            value={dutyCycle}
                            onChange={(e) => setDutyCycle(parseFloat(e.target.value) || 0.5)}
                            className="h-8 text-xs font-mono"
                          />
                        </div>
                      )}
                    </div>
                  )}

                  {inputType === "expression" && (
                    <div className="space-y-1.5">
                      <label className="text-[11px] font-semibold text-foreground flex items-center justify-between">
                        <span>Expression u(t)</span>
                        {fieldErrors["input_signal.expression"] && (
                          <span className="text-destructive text-[10px]">
                            {fieldErrors["input_signal.expression"]}
                          </span>
                        )}
                      </label>
                      <Input
                        type="text"
                        placeholder="e.g. sin(2*pi*t) + 0.5*u(t)"
                        value={expression}
                        onChange={(e) => setExpression(e.target.value)}
                        className="h-9 text-xs font-mono"
                      />
                      <p className="text-[10px] text-muted-foreground leading-snug">
                        Variables: <code className="font-mono">t</code>
                        {domain === "discrete" ? " (or k)" : ""}. Functions: <code className="font-mono">u(t)</code>,{" "}
                        <code className="font-mono">ramp(t)</code>, <code className="font-mono">impulse(t)</code>,{" "}
                        <code className="font-mono">sin</code>, <code className="font-mono">cos</code>,{" "}
                        <code className="font-mono">exp</code>, <code className="font-mono">sinc</code>. Use decimal notation (no <code className="font-mono">1e-6</code> or <code className="font-mono">2e3</code>).
                      </p>
                    </div>
                  )}
                </div>
              </div>

              {/* Collapsible Time Horizon Options */}
              <div className="space-y-3 pt-1">
                <button
                  type="button"
                  onClick={() => setTimeOptionsOpen(!timeOptionsOpen)}
                  className="flex items-center justify-between w-full py-2 text-xs font-semibold text-muted-foreground hover:text-foreground transition-colors border-t border-border"
                >
                  <span className="flex items-center gap-1.5">
                    <Settings2 className="h-3.5 w-3.5" />
                    Time Horizon &amp; Density Options
                  </span>
                  {timeOptionsOpen ? (
                    <ChevronUp className="h-4 w-4" />
                  ) : (
                    <ChevronDown className="h-4 w-4" />
                  )}
                </button>

                {timeOptionsOpen && (
                  <div className="space-y-3 p-4 rounded-lg border bg-muted/20 animate-in fade-in-50">
                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                      <div className="space-y-1">
                        <label className="text-[11px] font-semibold text-foreground flex items-center justify-between">
                          <span>Start Time (s)</span>
                          {fieldErrors.t_start && (
                            <span className="text-destructive text-[10px]">
                              {fieldErrors.t_start}
                            </span>
                          )}
                        </label>
                        <Input
                          type="number"
                          step="any"
                          min="0"
                          placeholder="0.0"
                          value={tStart}
                          onChange={(e) => setTStart(e.target.value)}
                          className="h-8 text-xs font-mono"
                        />
                      </div>

                      <div className="space-y-1">
                        <label className="text-[11px] font-semibold text-foreground flex items-center justify-between">
                          <span>End Time (s)</span>
                          {fieldErrors.t_end && (
                            <span className="text-destructive text-[10px]">
                              {fieldErrors.t_end}
                            </span>
                          )}
                        </label>
                        <Input
                          type="number"
                          step="any"
                          placeholder="Auto (default)"
                          value={tEnd}
                          onChange={(e) => setTEnd(e.target.value)}
                          className="h-8 text-xs font-mono"
                        />
                      </div>
                    </div>

                    {domain === "continuous" && (
                      <div className="space-y-1">
                        <div className="flex items-center justify-between">
                          <label className="text-[11px] font-semibold text-foreground">
                            Simulation Points (10 – 5000)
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
                          value={numPoints}
                          onChange={(e) => setNumPoints(e.target.value)}
                          className="h-8 text-xs font-mono"
                        />
                      </div>
                    )}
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
                    <span>{loading ? "Simulating..." : "Simulate Response"}</span>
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
              <strong>Tip:</strong> All 5 standard step performance metrics (Rise Time, 2% Settling Time, Peak Time, % Overshoot, Steady-State Error) are computed automatically for stable step responses.
            </p>
          </div>
        </div>

        {/* Right Column: Warnings, Plot, and Metrics */}
        <div className="lg:col-span-7 space-y-6">
          {generalError && <ErrorBanner message={generalError} />}

          <WarningBanner warnings={warnings} />

          <Card className="border-border bg-card shadow-xs overflow-hidden">
            <CardHeader className="pb-2 flex flex-row items-center justify-between">
              <div>
                <CardTitle className="text-base font-bold">Interactive Time-Domain Plot</CardTitle>
                <CardDescription className="text-xs">
                  System output response y(t) and reference excitation input u(t).
                </CardDescription>
              </div>
            </CardHeader>
            <CardContent className="pt-2">
              <TimeDomainPlot plotData={plotData} results={results} />
            </CardContent>
          </Card>

          {results && (
            <Card className="border-border bg-card shadow-xs">
              <CardHeader className="pb-3">
                <CardTitle className="text-base font-bold">
                  Transient &amp; Steady-State Performance Metrics
                </CardTitle>
                <CardDescription className="text-xs">
                  10–90% Rise Time, 2% Settling Time, Peak Overshoot, and Steady-State Error.
                </CardDescription>
              </CardHeader>
              <CardContent>
                <TimeDomainResultsTable results={results} />
              </CardContent>
            </Card>
          )}
        </div>
      </div>
    </div>
  );
};

