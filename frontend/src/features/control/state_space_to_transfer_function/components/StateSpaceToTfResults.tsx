import React from "react";
import { StateSpaceToTfResults as SsToTfResultsType } from "@/api/types";
import { Badge } from "@/components/ui/badge";
import { MathView } from "@/components/math/MathView";
import { ComplexListWithConverter } from "@/features/control/components/ComplexNumberView";

interface StateSpaceToTfResultsProps {
  results: SsToTfResultsType | null;
}

function formatCoeffList(coeffs: number[]): string {
  return coeffs
    .map((c) => {
      if (Math.abs(c - Math.round(c)) < 1e-8 && Math.abs(c) < 1e9) {
        return String(Math.round(c));
      }
      return Number(c.toPrecision(6)).toString();
    })
    .join(", ");
}

export const StateSpaceToTfResults: React.FC<StateSpaceToTfResultsProps> = ({ results }) => {
  if (!results) return null;

  const {
    domain,
    dt,
    state_order,
    tf_order,
    numerator,
    denominator,
    expression,
    poles,
    zeros,
    hidden_modes,
    dc_gain,
  } = results;

  const isDiscrete = domain === "discrete";

  return (
    <div className="space-y-4">
      {/* Rendered Transfer Function Banner */}
      <div className="rounded-lg border border-primary/30 bg-primary/5 p-5 space-y-3 shadow-xs">
        <div className="flex items-center justify-between flex-wrap gap-2">
          <span className="text-[11px] font-semibold uppercase tracking-wider text-muted-foreground">
            Minimal Transfer Function
          </span>
          <div className="flex items-center gap-2">
            <Badge variant="outline" className="text-[10px] font-mono">
              {isDiscrete ? `Discrete (dt = ${dt}s)` : "Continuous (s-domain)"}
            </Badge>
            {hidden_modes.length > 0 && (
              <Badge variant="warning" className="text-[10px]">
                {hidden_modes.length} Hidden Mode{hidden_modes.length > 1 ? "s" : ""} Cancelled
              </Badge>
            )}
          </div>
        </div>

        <div className="min-h-[60px] flex items-center justify-center py-2 overflow-x-auto text-foreground">
          <MathView latex={expression.latex} />
        </div>

        <div className="rounded border bg-background/70 px-3 py-2 font-mono text-xs text-muted-foreground overflow-x-auto">
          {expression.text}
        </div>
      </div>

      {/* Key Metrics & Polynomial Coefficients */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
        <div className="rounded-lg border bg-card p-3.5 space-y-1 shadow-xs">
          <span className="text-[11px] font-semibold text-muted-foreground uppercase tracking-wider block">
            Model Order
          </span>
          <div className="text-lg font-bold font-mono text-foreground">
            n = {state_order} → {tf_order}
          </div>
          <div className="text-xs text-muted-foreground">
            {hidden_modes.length === 0
              ? "Minimal realization (no cancellations)"
              : `${state_order - tf_order} mode(s) cancelled`}
          </div>
        </div>

        <div className="rounded-lg border bg-card p-3.5 space-y-1 shadow-xs">
          <span className="text-[11px] font-semibold text-muted-foreground uppercase tracking-wider block">
            DC Gain {isDiscrete ? "G(1)" : "G(0)"}
          </span>
          <div className="text-lg font-bold font-mono text-foreground">
            {dc_gain !== null ? Number(dc_gain.toPrecision(6)) : "∞ (Infinite)"}
          </div>
          <div className="text-xs text-muted-foreground">
            Steady-state gain
          </div>
        </div>

        <div className="rounded-lg border bg-card p-3.5 space-y-1 shadow-xs">
          <span className="text-[11px] font-semibold text-muted-foreground uppercase tracking-wider block">
            Polynomial Coefficients
          </span>
          <div className="text-xs font-mono text-foreground truncate" title={`[${formatCoeffList(numerator)}]`}>
            Num: [{formatCoeffList(numerator)}]
          </div>
          <div className="text-xs font-mono text-foreground truncate" title={`[${formatCoeffList(denominator)}]`}>
            Den: [{formatCoeffList(denominator)}]
          </div>
        </div>
      </div>

      {/* Poles, Zeros, and Hidden Modes */}
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
        <ComplexListWithConverter
          title="Transfer Function Poles"
          items={poles}
          emptyMessage="No finite poles"
          highlightRhp={!isDiscrete}
        />
        <ComplexListWithConverter
          title="Transfer Function Zeros"
          items={zeros}
          emptyMessage="No finite zeros"
          highlightRhp={false}
        />
      </div>

      {hidden_modes.length > 0 && (
        <ComplexListWithConverter
          title="Cancelled Hidden Modes (Eigenvalues of A)"
          items={hidden_modes}
          emptyMessage="None"
          highlightRhp={!isDiscrete}
        />
      )}
    </div>
  );
};

