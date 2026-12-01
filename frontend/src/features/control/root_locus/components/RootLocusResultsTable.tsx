import React, { useState } from "react";
import { RootLocusResults, GainPointItem } from "@/api/types";
import { Badge } from "@/components/ui/badge";
import {
  AngleUnit,
  ComplexFormat,
  ComplexListWithConverter,
  formatComplexNumber,
} from "@/features/control/components/ComplexNumberView";

interface RootLocusResultsTableProps {
  results: RootLocusResults | null;
}

const GainPointListCard: React.FC<{
  title: string;
  items: GainPointItem[];
  emptyMessage: string;
}> = ({ title, items, emptyMessage }) => {
  const [format, setFormat] = useState<ComplexFormat>("rect");
  const [angleUnit, setAngleUnit] = useState<AngleUnit>("deg");

  return (
    <div className="rounded-lg border bg-card p-3 space-y-2">
      <div className="flex items-center justify-between border-b pb-1.5">
        <span className="font-semibold text-foreground text-xs">
          {title} ({items.length})
        </span>
        {items.length > 0 && (
          <div className="flex items-center gap-1.5 text-[10px]">
            <div className="flex rounded border p-0.5 bg-muted/40">
              <button
                type="button"
                onClick={() => setFormat("rect")}
                className={`px-1.5 py-0.5 rounded transition-colors ${
                  format === "rect"
                    ? "bg-background text-foreground font-semibold shadow-xs"
                    : "text-muted-foreground hover:text-foreground"
                }`}
              >
                Rect
              </button>
              <button
                type="button"
                onClick={() => setFormat("polar")}
                className={`px-1.5 py-0.5 rounded transition-colors ${
                  format === "polar"
                    ? "bg-background text-foreground font-semibold shadow-xs"
                    : "text-muted-foreground hover:text-foreground"
                }`}
              >
                Polar
              </button>
            </div>
            {format === "polar" && (
              <div className="flex rounded border p-0.5 bg-muted/40">
                <button
                  type="button"
                  onClick={() => setAngleUnit("deg")}
                  className={`px-1.5 py-0.5 rounded transition-colors ${
                    angleUnit === "deg"
                      ? "bg-background text-foreground font-semibold shadow-xs"
                      : "text-muted-foreground hover:text-foreground"
                  }`}
                >
                  °
                </button>
                <button
                  type="button"
                  onClick={() => setAngleUnit("rad")}
                  className={`px-1.5 py-0.5 rounded transition-colors ${
                    angleUnit === "rad"
                      ? "bg-background text-foreground font-semibold shadow-xs"
                      : "text-muted-foreground hover:text-foreground"
                  }`}
                >
                  rad
                </button>
              </div>
            )}
          </div>
        )}
      </div>

      {items.length === 0 ? (
        <span className="text-muted-foreground text-xs">{emptyMessage}</span>
      ) : (
        <div className="space-y-1 max-h-36 overflow-y-auto pr-1 text-xs">
          {items.map((item, idx) => (
            <div
              key={idx}
              className="flex items-center justify-between py-0.5 border-b border-border/40 font-mono text-[11px] gap-2"
            >
              <span className="text-foreground">
                {formatComplexNumber(item.point, format, angleUnit)}
              </span>
              <Badge variant="outline" className="text-[10px] font-mono">
                K = {Number(item.gain.toPrecision(4))}
              </Badge>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};

export const RootLocusResultsTable: React.FC<RootLocusResultsTableProps> = ({ results }) => {
  const [angleUnit, setAngleUnit] = useState<AngleUnit>("deg");

  if (!results) return null;

  const {
    domain,
    dt,
    open_loop_poles,
    open_loop_zeros,
    num_branches,
    asymptotes,
    breakaway_points,
    stability_boundary_crossings,
    gain_range,
  } = results;

  const isDiscrete = domain === "discrete";

  const formatAngles = (angles: number[]) => {
    if (angles.length === 0) return "None";
    return angles
      .map((deg) =>
        angleUnit === "rad"
          ? `${((deg * Math.PI) / 180).toFixed(3)} rad`
          : `${Number(deg.toFixed(2))}°`
      )
      .join(", ");
  };

  return (
    <div className="space-y-4">
      {/* Top Summary Strip */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
        <div className="rounded-lg border bg-card p-3.5 space-y-1 shadow-xs">
          <div className="flex items-center justify-between">
            <span className="text-[11px] font-semibold text-muted-foreground uppercase tracking-wider">
              Locus Overview
            </span>
            <Badge variant="outline" className="text-[10px] font-mono">
              {isDiscrete ? `z-plane (dt=${dt}s)` : "s-plane"}
            </Badge>
          </div>
          <div className="text-lg font-bold font-mono text-foreground">
            {num_branches} {num_branches === 1 ? "Branch" : "Branches"}
          </div>
          <div className="text-xs text-muted-foreground">
            {open_loop_poles.length} poles, {open_loop_zeros.length} zeros
          </div>
        </div>

        <div className="rounded-lg border bg-card p-3.5 space-y-1 shadow-xs">
          <div className="flex items-center justify-between">
            <span className="text-[11px] font-semibold text-muted-foreground uppercase tracking-wider">
              Asymptotes ({asymptotes.count})
            </span>
            <div className="flex rounded border p-0.5 bg-muted/40 text-[10px]">
              <button
                type="button"
                onClick={() => setAngleUnit("deg")}
                className={`px-1.5 py-0.2 rounded ${
                  angleUnit === "deg"
                    ? "bg-background text-foreground font-semibold"
                    : "text-muted-foreground"
                }`}
              >
                °
              </button>
              <button
                type="button"
                onClick={() => setAngleUnit("rad")}
                className={`px-1.5 py-0.2 rounded ${
                  angleUnit === "rad"
                    ? "bg-background text-foreground font-semibold"
                    : "text-muted-foreground"
                }`}
              >
                rad
              </button>
            </div>
          </div>
          <div className="text-sm font-bold font-mono text-foreground">
            Centroid σₐ = {asymptotes.centroid !== null ? asymptotes.centroid.toFixed(3) : "—"}
          </div>
          <div className="text-xs text-muted-foreground font-mono truncate" title={formatAngles(asymptotes.angles_deg)}>
            θ: {formatAngles(asymptotes.angles_deg)}
          </div>
        </div>

        <div className="rounded-lg border bg-card p-3.5 space-y-1 shadow-xs">
          <span className="text-[11px] font-semibold text-muted-foreground uppercase tracking-wider block">
            Evaluated Gain Range
          </span>
          <div className="text-sm font-bold font-mono text-foreground">
            {gain_range.min !== null && gain_range.max !== null
              ? `${Number(gain_range.min.toPrecision(4))} → ${Number(gain_range.max.toPrecision(4))}`
              : "—"}
          </div>
          <div className="text-xs text-muted-foreground">
            {gain_range.num_points} gain samples
          </div>
        </div>
      </div>

      {/* Breakaways & Stability Crossings */}
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
        <GainPointListCard
          title="Breakaway / Break-in Points"
          items={breakaway_points}
          emptyMessage="No breakaway or break-in points (K ≥ 0)"
        />
        <GainPointListCard
          title={isDiscrete ? "Unit-Circle Crossings (|z| = 1)" : "jω-Axis Crossings"}
          items={stability_boundary_crossings}
          emptyMessage={
            isDiscrete
              ? "No unit-circle crossings for K ≥ 0"
              : "No imaginary-axis crossings for K ≥ 0"
          }
        />
      </div>

      {/* Open-Loop Poles and Zeros */}
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
        <ComplexListWithConverter
          title="Open-Loop Poles (K = 0)"
          items={open_loop_poles}
          emptyMessage="No open-loop poles"
          highlightRhp={!isDiscrete}
        />
        <ComplexListWithConverter
          title="Open-Loop Zeros (K → ∞)"
          items={open_loop_zeros}
          emptyMessage="No finite zeros"
          highlightRhp={false}
        />
      </div>
    </div>
  );
};

