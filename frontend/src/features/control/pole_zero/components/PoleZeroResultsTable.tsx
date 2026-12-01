import React, { useState } from "react";
import { ShieldCheck, ShieldAlert, AlertTriangle } from "lucide-react";
import { PoleZeroResults, TableWrapper } from "@/api/types";
import { Badge } from "@/components/ui/badge";
import { ComplexListWithConverter } from "@/features/control/components/ComplexNumberView";

interface PoleZeroResultsTableProps {
  results: PoleZeroResults | null;
  tables?: TableWrapper[];
}

export const PoleZeroResultsTable: React.FC<PoleZeroResultsTableProps> = ({
  results,
  tables = [],
}) => {
  const [angleUnit, setAngleUnit] = useState<"deg" | "rad">("deg");

  if (!results) return null;

  const {
    domain,
    dt,
    stability_status,
    poles,
    zeros,
    num_poles,
    num_zeros,
    unstable_pole_count,
    boundary_pole_count,
  } = results;

  const isDiscrete = domain === "discrete";
  const summaryTable = tables.find((t) => t.id === "pole-zero-summary");

  const bannerConfig =
    stability_status === "stable"
      ? {
          containerClass:
            "border-emerald-500/40 bg-emerald-500/10 text-emerald-950 dark:text-emerald-200",
          icon: <ShieldCheck className="h-6 w-6 text-emerald-600 dark:text-emerald-400 shrink-0" />,
          title: "System is Stable",
          badgeVariant: "success" as const,
          badgeLabel: "Stable",
          subtitle: isDiscrete
            ? `All ${num_poles} pole(s) lie strictly inside the unit circle (|z| < 1).`
            : `All ${num_poles} pole(s) lie strictly in the open left-half plane (Re(s) < 0).`,
        }
      : stability_status === "marginally_stable"
        ? {
            containerClass:
              "border-amber-500/40 bg-amber-500/10 text-amber-950 dark:text-amber-200",
            icon: <AlertTriangle className="h-6 w-6 text-amber-600 dark:text-amber-400 shrink-0" />,
            title: "System is Marginally Stable",
            badgeVariant: "warning" as const,
            badgeLabel: "Marginally Stable",
            subtitle: isDiscrete
              ? `${boundary_pole_count} simple pole(s) lie on the unit circle (|z| = 1) with none outside.`
              : `${boundary_pole_count} simple pole(s) lie on the jω-axis (Re(s) = 0) with none in the RHP.`,
          }
        : {
            containerClass:
              "border-destructive/40 bg-destructive/10 text-destructive dark:text-destructive-foreground",
            icon: <ShieldAlert className="h-6 w-6 text-destructive shrink-0" />,
            title: "System is Unstable",
            badgeVariant: "destructive" as const,
            badgeLabel: "Unstable",
            subtitle:
              unstable_pole_count > 0
                ? isDiscrete
                  ? `${unstable_pole_count} pole(s) lie outside the unit circle (|z| > 1).`
                  : `${unstable_pole_count} pole(s) lie in the right-half plane (Re(s) > 0).`
                : "Repeated pole(s) lie on the stability boundary.",
          };

  const formatAngle = (degVal: unknown) => {
    if (typeof degVal !== "number") return "—";
    if (angleUnit === "rad") {
      return `${((degVal * Math.PI) / 180).toFixed(3)} rad`;
    }
    return `${degVal.toFixed(2)}°`;
  };

  return (
    <div className="space-y-4">
      {/* Stability Verdict Banner */}
      <div
        className={`rounded-lg border p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3 shadow-xs ${bannerConfig.containerClass}`}
      >
        <div className="flex items-center gap-3">
          {bannerConfig.icon}
          <div>
            <div className="flex items-center gap-2 flex-wrap">
              <h4 className="font-bold text-sm tracking-tight">{bannerConfig.title}</h4>
              <Badge variant={bannerConfig.badgeVariant} className="text-[10px]">
                {bannerConfig.badgeLabel}
              </Badge>
              <Badge variant="outline" className="text-[10px] font-mono">
                {isDiscrete ? `z-plane (dt=${dt}s)` : "s-plane"}
              </Badge>
            </div>
            <p className="text-xs text-muted-foreground mt-0.5">{bannerConfig.subtitle}</p>
          </div>
        </div>

        <div className="flex items-center gap-4 text-xs font-mono self-end sm:self-center border-t sm:border-t-0 sm:border-l pt-2 sm:pt-0 sm:pl-4 border-border">
          <div>
            <span className="text-[10px] text-muted-foreground uppercase block font-sans">
              Poles
            </span>
            <span className="font-bold">{num_poles}</span>
          </div>
          <div>
            <span className="text-[10px] text-muted-foreground uppercase block font-sans">
              Zeros
            </span>
            <span className="font-bold">{num_zeros}</span>
          </div>
          <div>
            <span className="text-[10px] text-muted-foreground uppercase block font-sans">
              Unstable
            </span>
            <span className="font-bold">{unstable_pole_count}</span>
          </div>
        </div>
      </div>

      {/* Poles and Zeros with Rectangular/Polar Converter */}
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
        <ComplexListWithConverter
          title="System Poles"
          items={poles}
          emptyMessage="No finite poles"
          highlightRhp={!isDiscrete}
        />
        <ComplexListWithConverter
          title="System Zeros"
          items={zeros}
          emptyMessage="No finite zeros"
          highlightRhp={false}
        />
      </div>

      {/* Summary Table with Multiplicity, Damping Ratio, Natural Frequency */}
      {summaryTable && summaryTable.rows.length > 0 && (
        <div className="rounded-lg border bg-card overflow-hidden">
          <div className="flex items-center justify-between px-3 py-2 border-b bg-muted/30">
            <span className="text-xs font-semibold text-foreground">
              {summaryTable.title}
            </span>
            <div className="flex items-center gap-1.5 text-[10px]">
              <span className="text-muted-foreground">Angle:</span>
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
            </div>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-xs text-left">
              <thead className="bg-muted/20 text-[11px] text-muted-foreground border-b">
                <tr>
                  <th className="py-2 px-3 font-semibold">Type</th>
                  <th className="py-2 px-3 font-semibold">Real</th>
                  <th className="py-2 px-3 font-semibold">Imag</th>
                  <th className="py-2 px-3 font-semibold">Magnitude</th>
                  <th className="py-2 px-3 font-semibold">
                    Angle ({angleUnit === "deg" ? "°" : "rad"})
                  </th>
                  <th className="py-2 px-3 font-semibold">Mult.</th>
                  <th className="py-2 px-3 font-semibold">Damping (ζ)</th>
                  <th className="py-2 px-3 font-semibold">ωn (rad/s)</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border/50 font-mono text-[11px]">
                {summaryTable.rows.map((row, idx) => {
                  const kind = String(row.kind ?? "");
                  const re = typeof row.re === "number" ? row.re.toFixed(4) : "—";
                  const im = typeof row.im === "number" ? row.im.toFixed(4) : "—";
                  const mag = typeof row.magnitude === "number" ? row.magnitude.toFixed(4) : "—";
                  const mult = typeof row.multiplicity === "number" ? row.multiplicity : "—";
                  const zeta =
                    typeof row.damping_ratio === "number" ? row.damping_ratio.toFixed(4) : "—";
                  const wn =
                    typeof row.natural_freq === "number" ? row.natural_freq.toFixed(4) : "—";

                  return (
                    <tr key={idx} className="hover:bg-muted/20">
                      <td className="py-1.5 px-3 font-sans">
                        <Badge
                          variant={kind === "pole" ? "secondary" : "outline"}
                          className="text-[10px] capitalize"
                        >
                          {kind}
                        </Badge>
                      </td>
                      <td className="py-1.5 px-3">{re}</td>
                      <td className="py-1.5 px-3">{im}</td>
                      <td className="py-1.5 px-3">{mag}</td>
                      <td className="py-1.5 px-3">{formatAngle(row.angle_deg)}</td>
                      <td className="py-1.5 px-3">{mult}</td>
                      <td className="py-1.5 px-3">{zeta}</td>
                      <td className="py-1.5 px-3">{wn}</td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
};

