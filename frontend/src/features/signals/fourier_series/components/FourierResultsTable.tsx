import React from "react";
import { FourierSeriesResults, TableWrapper } from "@/api/types";
import { Badge } from "@/components/ui/badge";
import { MathView } from "@/components/math/MathView";

interface FourierResultsTableProps {
  results: FourierSeriesResults | null;
  tables: TableWrapper[];
}

function fmtNum(val: number | null | undefined, unit: string = ""): string {
  if (val === null || val === undefined) return "—";
  if (Math.abs(val) < 1e-10) return `0${unit}`;
  if (Math.abs(val) < 0.001 || Math.abs(val) >= 1_000_000) {
    return `${val.toExponential(3)}${unit}`;
  }
  return `${Number(val.toPrecision(4))}${unit}`;
}

const SYMMETRY_LABELS: Record<FourierSeriesResults["symmetry"], string> = {
  even: "Even Symmetry",
  odd: "Odd Symmetry",
  half_wave: "Half-Wave Symmetry",
  none: "General Asymmetric",
};

export const FourierResultsTable: React.FC<FourierResultsTableProps> = ({
  results,
  tables,
}) => {
  if (!results) return null;

  return (
    <div className="space-y-4">
      <div className="rounded-lg border border-border bg-card p-4 space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2 flex-wrap">
            <h4 className="font-semibold text-sm tracking-tight">Fourier Series Summary</h4>
            <Badge variant="outline" className="text-[10px]">
              {SYMMETRY_LABELS[results.symmetry]}
            </Badge>
          </div>
          <span className="text-xs font-mono text-muted-foreground">
            T = {fmtNum(results.period, " s")} · f₀ = {fmtNum(results.fundamental_freq_hz, " Hz")} · ω₀ ={" "}
            {fmtNum(results.fundamental_omega, " rad/s")}
          </span>
        </div>

        <div className="rounded-md bg-muted/40 border border-border/60 p-3 overflow-x-auto">
          <div className="text-[10px] uppercase tracking-wider text-muted-foreground mb-1">
            Trigonometric Series Expansion
          </div>
          <MathView latex={`x(t) \\approx ${results.series_latex}`} displayMode={false} />
        </div>

        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
          <div className="rounded-md border border-border/60 p-2.5">
            <div className="text-[10px] uppercase tracking-wider text-muted-foreground">
              DC Component a₀
            </div>
            <div className="font-mono font-semibold text-sm mt-0.5">{fmtNum(results.a0)}</div>
          </div>
          <div className="rounded-md border border-border/60 p-2.5">
            <div className="text-[10px] uppercase tracking-wider text-muted-foreground">
              Signal RMS
            </div>
            <div className="font-mono font-semibold text-sm mt-0.5">
              {fmtNum(results.rms_value)}
            </div>
          </div>
          <div className="rounded-md border border-border/60 p-2.5">
            <div className="text-[10px] uppercase tracking-wider text-muted-foreground">
              Partial-Sum RMS
            </div>
            <div className="font-mono font-semibold text-sm mt-0.5">
              {fmtNum(results.truncated_rms_value)}
            </div>
          </div>
          <div className="rounded-md border border-border/60 p-2.5">
            <div className="text-[10px] uppercase tracking-wider text-muted-foreground">
              Parseval Energy Captured
            </div>
            <div className="font-mono font-semibold text-sm mt-0.5">
              {(results.parseval_energy_ratio * 100).toFixed(2)}%
            </div>
          </div>
        </div>
      </div>

      {tables.map((table) => (
        <div key={table.id} className="rounded-lg border border-border bg-card overflow-hidden">
          <div className="px-4 py-2.5 border-b border-border bg-muted/30 flex items-center justify-between">
            <h5 className="text-xs font-semibold tracking-tight">{table.title}</h5>
            <span className="text-[11px] text-muted-foreground font-mono">
              {table.rows.length} harmonics (n = 0..{results.num_harmonics})
            </span>
          </div>
          <div className="max-h-72 overflow-y-auto">
            <table className="w-full text-xs">
              <thead className="bg-muted/40 sticky top-0 border-b border-border">
                <tr>
                  {table.columns.map((col) => (
                    <th
                      key={col.key}
                      className="text-left px-3 py-2 font-medium text-muted-foreground"
                    >
                      {col.label}
                      {col.unit ? ` (${col.unit})` : ""}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-border/60 font-mono">
                {table.rows.map((row, idx) => (
                  <tr key={idx} className="hover:bg-muted/20">
                    {table.columns.map((col) => {
                      const val = row[col.key];
                      return (
                        <td key={col.key} className="px-3 py-1.5">
                          {typeof val === "number" ? fmtNum(val) : String(val ?? "—")}
                        </td>
                      );
                    })}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      ))}
    </div>
  );
};

