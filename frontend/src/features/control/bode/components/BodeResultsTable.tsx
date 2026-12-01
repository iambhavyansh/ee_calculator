import React, { useState } from "react";
import { ShieldCheck, ShieldAlert } from "lucide-react";
import { BodeResults } from "@/api/types";
import { Badge } from "@/components/ui/badge";
import { ComplexListWithConverter } from "@/features/control/components/ComplexNumberView";

interface BodeResultsTableProps {
  results: BodeResults | null;
}

export const BodeResultsTable: React.FC<BodeResultsTableProps> = ({ results }) => {
  const [angleUnit, setAngleUnit] = useState<"deg" | "rad">("deg");

  if (!results) return null;

  const {
    is_stable,
    gain_margin_db,
    gain_margin_freq,
    phase_margin_deg,
    phase_margin_freq,
    bandwidth_freq,
    poles,
    zeros,
  } = results;

  // Format phase margin according to angle unit
  const formatPhaseMargin = () => {
    if (phase_margin_deg === null) return "∞ (Infinite)";
    if (angleUnit === "rad") {
      const rad = (phase_margin_deg * Math.PI) / 180;
      return `${rad.toFixed(3)} rad`;
    }
    return `${phase_margin_deg.toFixed(2)}°`;
  };

  return (
    <div className="space-y-4">
      {/* Stability Verdict Banner */}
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
            <div className="flex items-center gap-2">
              <h4 className="font-bold text-sm tracking-tight">
                {is_stable ? "Closed-Loop System is Stable" : "Closed-Loop System is Unstable"}
              </h4>
              <Badge variant={is_stable ? "success" : "destructive"} className="text-[10px]">
                {is_stable ? "Stable" : "Unstable"}
              </Badge>
            </div>
            <p className="text-xs text-muted-foreground mt-0.5">
              {is_stable
                ? "All closed-loop poles lie strictly in the stable region (LHP for continuous, interior of unit circle for discrete)."
                : "One or more closed-loop poles lie on or outside the stability boundary."}
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2 self-end sm:self-center border-t sm:border-t-0 sm:border-l pt-2 sm:pt-0 sm:pl-4 border-border text-xs">
          <span className="text-[11px] text-muted-foreground">Angle Unit:</span>
          <div className="flex rounded border p-0.5 bg-muted/40">
            <button
              type="button"
              onClick={() => setAngleUnit("deg")}
              className={`px-1.5 py-0.5 rounded text-[10px] transition-colors ${
                angleUnit === "deg"
                  ? "bg-background text-foreground font-semibold shadow-xs"
                  : "text-muted-foreground hover:text-foreground"
              }`}
            >
              Degrees (°)
            </button>
            <button
              type="button"
              onClick={() => setAngleUnit("rad")}
              className={`px-1.5 py-0.5 rounded text-[10px] transition-colors ${
                angleUnit === "rad"
                  ? "bg-background text-foreground font-semibold shadow-xs"
                  : "text-muted-foreground hover:text-foreground"
              }`}
            >
              Radians
            </button>
          </div>
        </div>
      </div>

      {/* Stability Margins and Bandwidth Grid */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
        {/* Gain Margin Card */}
        <div className="rounded-lg border bg-card p-3.5 space-y-1 shadow-xs">
          <span className="text-[11px] font-semibold text-muted-foreground uppercase tracking-wider block">
            Gain Margin (GM)
          </span>
          <div className="text-lg font-bold font-mono text-foreground">
            {gain_margin_db !== null ? `${gain_margin_db.toFixed(2)} dB` : "∞ (Infinite)"}
          </div>
          <div className="text-xs text-muted-foreground flex items-center justify-between">
            <span>Phase Crossover (ω_pc):</span>
            <span className="font-mono">
              {gain_margin_freq !== null ? `${gain_margin_freq.toFixed(2)} rad/s` : "—"}
            </span>
          </div>
        </div>

        {/* Phase Margin Card */}
        <div className="rounded-lg border bg-card p-3.5 space-y-1 shadow-xs">
          <span className="text-[11px] font-semibold text-muted-foreground uppercase tracking-wider block">
            Phase Margin (PM)
          </span>
          <div className="text-lg font-bold font-mono text-foreground">
            {formatPhaseMargin()}
          </div>
          <div className="text-xs text-muted-foreground flex items-center justify-between">
            <span>Gain Crossover (ω_gc):</span>
            <span className="font-mono">
              {phase_margin_freq !== null ? `${phase_margin_freq.toFixed(2)} rad/s` : "—"}
            </span>
          </div>
        </div>

        {/* Bandwidth Card */}
        <div className="rounded-lg border bg-card p-3.5 space-y-1 shadow-xs">
          <span className="text-[11px] font-semibold text-muted-foreground uppercase tracking-wider block">
            -3 dB Bandwidth (ω_bw)
          </span>
          <div className="text-lg font-bold font-mono text-foreground">
            {bandwidth_freq !== null ? `${bandwidth_freq.toFixed(2)} rad/s` : "—"}
          </div>
          <div className="text-xs text-muted-foreground flex items-center justify-between">
            <span>Frequency in Hz:</span>
            <span className="font-mono">
              {bandwidth_freq !== null ? `${(bandwidth_freq / (2 * Math.PI)).toFixed(2)} Hz` : "—"}
            </span>
          </div>
        </div>
      </div>

      {/* Poles and Zeros with Rectangular/Polar Converter */}
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
        <ComplexListWithConverter
          title="Open-Loop Poles"
          items={poles}
          emptyMessage="No poles"
          highlightRhp={true}
        />
        <ComplexListWithConverter
          title="Open-Loop Zeros"
          items={zeros}
          emptyMessage="No finite zeros"
          highlightRhp={false}
        />
      </div>
    </div>
  );
};
