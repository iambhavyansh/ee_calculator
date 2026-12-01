import React from "react";
import { ShieldCheck, ShieldAlert } from "lucide-react";
import { TimeDomainResults } from "@/api/types";
import { Badge } from "@/components/ui/badge";
import { MathView } from "@/components/math/MathView";

interface TimeDomainResultsTableProps {
  results: TimeDomainResults | null;
}

function formatMetric(val: number | null | undefined, suffix: string = ""): string {
  if (val === null || val === undefined) return "—";
  if (Math.abs(val) < 1e-9) return `0${suffix}`;
  if (Math.abs(val) < 0.001 || Math.abs(val) >= 1_000_000) {
    return `${val.toExponential(3)}${suffix}`;
  }
  return `${Number(val.toPrecision(4))}${suffix}`;
}

export const TimeDomainResultsTable: React.FC<TimeDomainResultsTableProps> = ({ results }) => {
  if (!results) return null;

  const { domain, dt, loop_mode, input_type, is_stable, time_range, metrics, expression_parsed } =
    results;
  const isDiscrete = domain === "discrete";

  return (
    <div className="space-y-4">
      {/* Status Banner */}
      <div
        className={`rounded-lg border p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3 shadow-xs ${
          is_stable
            ? "border-emerald-500/40 bg-emerald-500/10 text-emerald-950 dark:text-emerald-200"
            : "border-destructive/40 bg-destructive/10 text-destructive dark:text-destructive-foreground"
        }`}
      >
        <div className="flex items-center gap-3">
          {is_stable ? (
            <ShieldCheck className="h-6 w-6 text-emerald-600 dark:text-emerald-400 shrink-0" />
          ) : (
            <ShieldAlert className="h-6 w-6 text-destructive shrink-0" />
          )}
          <div>
            <div className="flex items-center gap-2 flex-wrap">
              <h4 className="font-bold text-sm tracking-tight">
                {is_stable ? "Simulated System is Stable" : "System is Unstable / Marginal"}
              </h4>
              <Badge variant={is_stable ? "success" : "destructive"} className="text-[10px]">
                {is_stable ? "Stable" : "Unstable / Marginal"}
              </Badge>
              <Badge variant="outline" className="text-[10px] font-mono">
                {loop_mode === "unity_closed_loop" ? "Closed-Loop" : "Open-Loop"}
              </Badge>
              <Badge variant="outline" className="text-[10px] font-mono capitalize">
                {input_type}
              </Badge>
            </div>
            <p className="text-xs text-muted-foreground mt-0.5">
              {isDiscrete ? `Discrete-time (dt = ${dt}s)` : "Continuous-time"} ·{" "}
              {time_range.start.toFixed(2)}s to {time_range.end.toFixed(2)}s ({time_range.num_points}{" "}
              points)
            </p>
          </div>
        </div>
      </div>

      {/* Parsed Custom Expression Preview */}
      {expression_parsed && (
        <div className="rounded-lg border bg-card p-3.5 space-y-1.5">
          <span className="text-[11px] font-semibold text-muted-foreground uppercase tracking-wider block">
            Parsed Input Expression
          </span>
          <div className="min-h-[32px] flex items-center overflow-x-auto">
            <MathView latex={`u(t) = ${expression_parsed.latex}`} />
          </div>
          <div className="text-[11px] font-mono text-muted-foreground">
            {expression_parsed.text}
          </div>
        </div>
      )}

      {/* 5 Standard Performance Metrics Grid */}
      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-3">
        <div className="rounded-lg border bg-card p-3 space-y-1 shadow-xs">
          <span className="text-[10px] font-semibold text-muted-foreground uppercase tracking-wider block">
            Rise Time (10–90%)
          </span>
          <div className="text-base font-bold font-mono text-foreground">
            {formatMetric(metrics.rise_time, " s")}
          </div>
        </div>

        <div className="rounded-lg border bg-card p-3 space-y-1 shadow-xs">
          <span className="text-[10px] font-semibold text-muted-foreground uppercase tracking-wider block">
            Settling Time (2%)
          </span>
          <div className="text-base font-bold font-mono text-foreground">
            {formatMetric(metrics.settling_time, " s")}
          </div>
        </div>

        <div className="rounded-lg border bg-card p-3 space-y-1 shadow-xs">
          <span className="text-[10px] font-semibold text-muted-foreground uppercase tracking-wider block">
            Overshoot (%Mp)
          </span>
          <div className="text-base font-bold font-mono text-foreground">
            {formatMetric(metrics.overshoot_pct, "%")}
          </div>
        </div>

        <div className="rounded-lg border bg-card p-3 space-y-1 shadow-xs">
          <span className="text-[10px] font-semibold text-muted-foreground uppercase tracking-wider block">
            Peak Time / Value
          </span>
          <div className="text-base font-bold font-mono text-foreground">
            {formatMetric(metrics.peak_time, " s")}
          </div>
          <div className="text-[11px] font-mono text-muted-foreground">
            y_pk: {formatMetric(metrics.peak_value)}
          </div>
        </div>

        <div className="rounded-lg border bg-card p-3 space-y-1 shadow-xs">
          <span className="text-[10px] font-semibold text-muted-foreground uppercase tracking-wider block">
            Steady-State Error
          </span>
          <div className="text-base font-bold font-mono text-foreground">
            {formatMetric(metrics.steady_state_error)}
          </div>
          <div className="text-[11px] font-mono text-muted-foreground">
            y_ss: {formatMetric(metrics.steady_state_value)}
          </div>
        </div>
      </div>
    </div>
  );
};

