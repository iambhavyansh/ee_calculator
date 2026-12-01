import React from "react";
import { ConvolutionResults, TableWrapper } from "@/api/types";
import { Badge } from "@/components/ui/badge";
import { MathView } from "@/components/math/MathView";

interface ConvolutionResultsTableProps {
  results: ConvolutionResults | null;
  tables: TableWrapper[];
}

function fmtVal(val: number | null | undefined, unit: string = ""): string {
  if (val === null || val === undefined) return "—";
  if (Math.abs(val) < 1e-9) return `0${unit}`;
  if (Math.abs(val) < 0.001 || Math.abs(val) >= 1_000_000) {
    return `${val.toExponential(3)}${unit}`;
  }
  return `${Number(val.toPrecision(4))}${unit}`;
}

export const ConvolutionResultsTable: React.FC<ConvolutionResultsTableProps> = ({
  results,
  tables,
}) => {
  if (!results) return null;

  const isDiscrete = results.mode === "discrete";

  return (
    <div className="space-y-4">
      <div className="rounded-lg border border-border bg-card p-4 space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <h4 className="font-semibold text-sm tracking-tight">Convolution Summary</h4>
            <Badge variant={isDiscrete ? "secondary" : "outline"} className="text-[10px]">
              {isDiscrete ? "Discrete Exact" : "Continuous Numerical"}
            </Badge>
          </div>
          <span className="text-xs font-mono text-muted-foreground">
            {isDiscrete
              ? `Support: [${results.y_start}, ${results.y_end}] (${results.y_length} samples)`
              : `Window: [${results.y_start}, ${results.y_end}] s · dt = ${fmtVal(results.dt, " s")}`}
          </span>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-xs">
          <div className="rounded-md bg-muted/40 border border-border/60 p-2.5 overflow-x-auto">
            <div className="text-[10px] uppercase tracking-wider text-muted-foreground mb-1">
              Input Signal {isDiscrete ? "x[n]" : "x(t)"}
            </div>
            <MathView
              latex={isDiscrete ? `x[n] = ${results.x_latex}` : `x(t) = ${results.x_latex}`}
              displayMode={false}
            />
          </div>
          <div className="rounded-md bg-muted/40 border border-border/60 p-2.5 overflow-x-auto">
            <div className="text-[10px] uppercase tracking-wider text-muted-foreground mb-1">
              Impulse Response {isDiscrete ? "h[n]" : "h(t)"}
            </div>
            <MathView
              latex={isDiscrete ? `h[n] = ${results.h_latex}` : `h(t) = ${results.h_latex}`}
              displayMode={false}
            />
          </div>
        </div>

        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 pt-1">
          <div className="rounded-md border border-border/60 p-2.5">
            <div className="text-[10px] uppercase tracking-wider text-muted-foreground">
              Peak Value
            </div>
            <div className="font-mono font-semibold text-sm mt-0.5">
              {fmtVal(results.peak_value)}
            </div>
          </div>
          <div className="rounded-md border border-border/60 p-2.5">
            <div className="text-[10px] uppercase tracking-wider text-muted-foreground">
              Peak Location
            </div>
            <div className="font-mono font-semibold text-sm mt-0.5">
              {isDiscrete ? `n = ${results.peak_at ?? "—"}` : fmtVal(results.peak_at, " s")}
            </div>
          </div>
          <div className="rounded-md border border-border/60 p-2.5">
            <div className="text-[10px] uppercase tracking-wider text-muted-foreground">
              {isDiscrete ? "Sequence Sum" : "Integral Area"}
            </div>
            <div className="font-mono font-semibold text-sm mt-0.5">
              {fmtVal(results.area_or_sum)}
            </div>
          </div>
          <div className="rounded-md border border-border/60 p-2.5">
            <div className="text-[10px] uppercase tracking-wider text-muted-foreground">
              Output Energy
            </div>
            <div className="font-mono font-semibold text-sm mt-0.5">
              {fmtVal(results.energy)}
            </div>
          </div>
        </div>
      </div>

      {tables.map((table) => (
        <div key={table.id} className="rounded-lg border border-border bg-card overflow-hidden">
          <div className="px-4 py-2.5 border-b border-border bg-muted/30 flex items-center justify-between">
            <h5 className="text-xs font-semibold tracking-tight">{table.title}</h5>
            <span className="text-[11px] text-muted-foreground font-mono">
              {table.rows.length} rows
            </span>
          </div>
          <div className="max-h-64 overflow-y-auto">
            <table className="w-full text-xs">
              <thead className="bg-muted/40 sticky top-0 border-b border-border">
                <tr>
                  {table.columns.map((col) => (
                    <th
                      key={col.key}
                      className="text-left px-4 py-2 font-medium text-muted-foreground"
                    >
                      {col.label}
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
                        <td key={col.key} className="px-4 py-1.5">
                          {typeof val === "number" ? fmtVal(val) : String(val ?? "—")}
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
