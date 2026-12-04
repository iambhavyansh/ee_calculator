import React from "react";
import { Cpu, Play, RotateCcw, Zap } from "lucide-react";
import { ErrorBanner } from "@/components/feedback/ErrorBanner";
import { WarningBanner } from "@/components/feedback/WarningBanner";
import { MathView } from "@/components/math/MathView";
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
import { CircuitNetlistEditor } from "@/features/circuits/components/CircuitNetlistEditor";
import { TheveninPlot } from "./components/TheveninPlot";
import { TheveninResultsTable } from "./components/TheveninResultsTable";
import {
  THEVENIN_PRESETS,
  useTheveninCalculation,
} from "./hooks/useTheveninCalculation";

const PASSIVE_TYPES = new Set(["resistor", "capacitor", "inductor", "impedance"]);

export const TheveninPage: React.FC = () => {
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
    applyPreset,
    handleReset,
  } = useTheveninCalculation();

  const passiveIds = draft.netlist.elements
    .filter((el) => PASSIVE_TYPES.has(el.type) && el.id.trim().length > 0)
    .map((el) => el.id.trim());

  return (
    <div className="container max-w-7xl py-6 space-y-6">
      {/* Header */}
      <div className="space-y-1">
        <div className="flex items-center gap-2.5 flex-wrap">
          <Cpu className="h-5 w-5 text-primary" />
          <h1 className="text-2xl font-bold tracking-tight">Thevenin Equivalent Calculator</h1>
          <Badge variant="secondary">Sync · DC / AC Phasor MNA</Badge>
        </div>
        <p className="text-sm text-muted-foreground">
          Reduce any linear DC or steady-state AC phasor network into its Thevenin equivalent{" "}
          <span>(V_th, Z_th)</span> across two port nodes or by extracting an existing passive load element.
        </p>
      </div>

      {/* Presets */}
      <div className="flex flex-wrap items-center gap-2">
        <span className="text-xs font-medium text-muted-foreground mr-1">Examples:</span>
        {THEVENIN_PRESETS.map((preset) => (
          <Button
            key={preset.id}
            type="button"
            variant="outline"
            size="sm"
            disabled={loading}
            onClick={() => applyPreset(preset)}
            className="text-xs h-7"
          >
            {preset.label}
          </Button>
        ))}
      </div>

      {/* Input Form */}
      <Card>
        <CardHeader className="pb-4">
          <CardTitle className="text-base">Circuit Netlist &amp; Port Definition</CardTitle>
          <CardDescription>
            Enter two-terminal elements (R, L, C, Z, V, I, VCVS, VCCS, CCVS, CCCS) and select either open terminals or a load element.
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-6">
          <CircuitNetlistEditor
            draft={draft.netlist}
            onChange={(updater) =>
              setDraft((prev) => ({
                ...prev,
                netlist:
                  typeof updater === "function" ? updater(prev.netlist) : updater,
              }))
            }
            disabled={loading}
          />

          {/* Port / Load Selection */}
          <div className="border-t pt-4 space-y-3">
            <div className="flex flex-wrap items-center gap-4">
              <div className="space-y-1.5">
                <label className="text-xs font-medium text-muted-foreground">
                  Port Specification
                </label>
                <div className="inline-flex rounded-md border bg-muted/40 p-0.5">
                  <button
                    type="button"
                    disabled={loading}
                    onClick={() => setDraft((prev) => ({ ...prev, portMode: "terminals" }))}
                    className={`px-3 py-1.5 text-xs font-medium rounded-sm transition-colors ${
                      draft.portMode === "terminals"
                        ? "bg-background text-foreground shadow-sm"
                        : "text-muted-foreground hover:text-foreground"
                    }`}
                  >
                    Terminal Nodes (a, b)
                  </button>
                  <button
                    type="button"
                    disabled={loading}
                    onClick={() =>
                      setDraft((prev) => ({
                        ...prev,
                        portMode: "load_element",
                        loadElementId: prev.loadElementId || passiveIds[0] || "",
                      }))
                    }
                    className={`px-3 py-1.5 text-xs font-medium rounded-sm transition-colors ${
                      draft.portMode === "load_element"
                        ? "bg-background text-foreground shadow-sm"
                        : "text-muted-foreground hover:text-foreground"
                    }`}
                  >
                    Extract Load Element
                  </button>
                </div>
              </div>

              {draft.portMode === "terminals" ? (
                <>
                  <div className="space-y-1.5 w-36">
                    <label htmlFor="term-pos" className="text-xs font-medium text-muted-foreground">
                      Terminal +
                    </label>
                    <Input
                      id="term-pos"
                      value={draft.terminalPos}
                      disabled={loading}
                      onChange={(e) =>
                        setDraft((prev) => ({ ...prev, terminalPos: e.target.value }))
                      }
                      className="h-8 text-xs font-mono"
                      placeholder="a"
                    />
                  </div>
                  <div className="space-y-1.5 w-36">
                    <label htmlFor="term-neg" className="text-xs font-medium text-muted-foreground">
                      Terminal -
                    </label>
                    <Input
                      id="term-neg"
                      value={draft.terminalNeg}
                      disabled={loading}
                      onChange={(e) =>
                        setDraft((prev) => ({ ...prev, terminalNeg: e.target.value }))
                      }
                      className="h-8 text-xs font-mono"
                      placeholder="0"
                    />
                  </div>
                </>
              ) : (
                <div className="space-y-1.5 w-60">
                  <label htmlFor="load-el-id" className="text-xs font-medium text-muted-foreground">
                    Load Element ID (passive)
                  </label>
                  {passiveIds.length > 0 ? (
                    <select
                      id="load-el-id"
                      value={draft.loadElementId}
                      disabled={loading}
                      onChange={(e) =>
                        setDraft((prev) => ({ ...prev, loadElementId: e.target.value }))
                      }
                      className="h-8 w-full rounded-md border border-input bg-background px-2 text-xs font-mono focus:outline-none focus:ring-1 focus:ring-ring"
                    >
                      {!passiveIds.includes(draft.loadElementId) && (
                        <option value={draft.loadElementId}>{draft.loadElementId || "-- select --"}</option>
                      )}
                      {passiveIds.map((id) => (
                        <option key={id} value={id}>
                          {id}
                        </option>
                      ))}
                    </select>
                  ) : (
                    <Input
                      id="load-el-id"
                      value={draft.loadElementId}
                      disabled={loading}
                      onChange={(e) =>
                        setDraft((prev) => ({ ...prev, loadElementId: e.target.value }))
                      }
                      className="h-8 text-xs font-mono"
                      placeholder="RL"
                    />
                  )}
                </div>
              )}
            </div>
          </div>

          <div className="flex flex-wrap gap-3">
            <Button
              type="button"
              disabled={loading}
              onClick={() => void handleCalculate()}
              className="gap-2"
            >
              <Play className="h-4 w-4" />
              {loading ? "Solving Circuit..." : "Compute Thevenin Equivalent"}
            </Button>
            <Button
              type="button"
              variant="outline"
              disabled={loading}
              onClick={handleReset}
              className="gap-2"
            >
              <RotateCcw className="h-4 w-4" />
              Reset
            </Button>
          </div>
        </CardContent>
      </Card>

      {generalError && <ErrorBanner message={generalError} />}
      {warnings.length > 0 && <WarningBanner warnings={warnings} />}

      {results && (
        <div className="space-y-6">
          {/* Summary KPI Cards */}
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            <Card>
              <CardHeader className="pb-2">
                <CardDescription>Thevenin Voltage (V_th)</CardDescription>
              </CardHeader>
              <CardContent className="overflow-x-auto overflow-y-hidden">
                <MathView latex={results.v_th.latex} displayMode={false} />
              </CardContent>
            </Card>

            <Card>
              <CardHeader className="pb-2">
                <CardDescription>Thevenin Impedance (Z_th)</CardDescription>
              </CardHeader>
              <CardContent className="overflow-x-auto overflow-y-hidden">
                {results.is_open_circuit ? (
                  <MathView latex="\infty\,\Omega" displayMode={false} />
                ) : results.z_th ? (
                  <MathView latex={results.z_th.latex} displayMode={false} />
                ) : (
                  <MathView latex="0\,\Omega" displayMode={false} />
                )}
              </CardContent>
            </Card>

            <Card>
              <CardHeader className="pb-2">
                <CardDescription>Norton Current (I_N)</CardDescription>
              </CardHeader>
              <CardContent className="overflow-x-auto overflow-y-hidden">
                {results.is_short_circuit || !results.norton_current ? (
                  <MathView latex="\infty\,\text{A}" displayMode={false} />
                ) : (
                  <MathView latex={results.norton_current.latex} displayMode={false} />
                )}
              </CardContent>
            </Card>

            <Card>
              <CardHeader className="pb-2">
                <CardDescription>Max Power Transfer (P_max)</CardDescription>
              </CardHeader>
              <CardContent className="space-y-1">
                {results.max_power_transfer.achievable &&
                results.max_power_transfer.max_power_w !== null ? (
                  <>
                    <div className="text-lg font-semibold font-mono">
                      {results.max_power_transfer.max_power_w.toPrecision(4)} W
                    </div>
                    {results.max_power_transfer.optimal_load_impedance && (
                      <div className="text-xs text-muted-foreground overflow-x-auto overflow-y-hidden">
                        <span>Match Z_L = </span>
                        <MathView
                          latex={results.max_power_transfer.optimal_load_impedance.latex}
                          displayMode={false}
                        />
                      </div>
                    )}
                  </>
                ) : (
                  <div className="text-xs text-muted-foreground">
                    {results.max_power_transfer.reason ?? "Undefined"}
                  </div>
                )}
              </CardContent>
            </Card>
          </div>

          {/* Load Analysis Card (if load_element_id was extracted) */}
          {results.load_analysis && (
            <Card>
              <CardHeader className="pb-3">
                <div className="flex items-center gap-2">
                  <Zap className="h-4 w-4 text-primary" />
                  <CardTitle className="text-base">
                    Connected Load Analysis ({results.load_analysis.load_element_id})
                  </CardTitle>
                </div>
              </CardHeader>
              <CardContent className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 text-sm">
                <div className="overflow-x-auto overflow-y-hidden">
                  <div className="text-xs text-muted-foreground mb-1">Load Voltage (V_L)</div>
                  <MathView latex={results.load_analysis.load_voltage.latex} displayMode={false} />
                </div>
                <div className="overflow-x-auto overflow-y-hidden">
                  <div className="text-xs text-muted-foreground mb-1">Load Current (I_L)</div>
                  <MathView latex={results.load_analysis.load_current.latex} displayMode={false} />
                </div>
                <div>
                  <div className="text-xs text-muted-foreground mb-1">Active / Reactive Power</div>
                  <div className="font-mono text-xs">
                    P_L = {results.load_analysis.load_active_power_w.toPrecision(4)} W
                    {results.mode === "ac" &&
                      ` | Q_L = ${results.load_analysis.load_reactive_power_var.toPrecision(4)} var`}
                  </div>
                </div>
                <div>
                  <div className="text-xs text-muted-foreground mb-1">Power Transfer Efficiency</div>
                  <div className="font-mono text-xs">
                    {results.load_analysis.efficiency_pct !== null
                      ? `${results.load_analysis.efficiency_pct.toFixed(2)}%`
                      : "N/A"}
                  </div>
                </div>
              </CardContent>
            </Card>
          )}

          {/* Plot + Parameters Table */}
          <Card>
            <CardHeader>
              <CardTitle className="text-base">
                Load Power &amp; Terminal Voltage Characteristic
              </CardTitle>
              <CardDescription>
                Active power P_L and terminal voltage |V_L| as a purely resistive load R_L varies across ({results.terminals[0]}, {results.terminals[1]}).
              </CardDescription>
            </CardHeader>
            <CardContent>
              <TheveninPlot plotData={plotData} />
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle className="text-base">Thevenin Summary &amp; Derivation</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="p-3 rounded-md bg-muted/30 border overflow-x-auto overflow-y-hidden">
                <MathView latex={results.equivalent_expression_latex} displayMode={false} />
              </div>

              <ol className="list-decimal list-inside space-y-1.5 text-sm text-muted-foreground">
                {results.steps.map((step, i) => (
                  <li key={i}>{step}</li>
                ))}
              </ol>

              <TheveninResultsTable tables={tables} />
            </CardContent>
          </Card>
        </div>
      )}
    </div>
  );
};
