import React from "react";
import { DifferentialEquationResults, TableWrapper } from "@/api/types";
import { Badge } from "@/components/ui/badge";
import { MathView } from "@/components/math/MathView";

interface DifferentialEquationResultsTableProps {
  results: DifferentialEquationResults | null;
  tables: TableWrapper[];
}

function fmtNum(val: number | null | undefined, unit: string = ""): string {
  if (val === null || val === undefined) return "—";
  if (Math.abs(val) < 1e-12) return `0${unit}`;
  if (Math.abs(val) < 0.001 || Math.abs(val) >= 1_000_000) {
    return `${val.toExponential(3)}${unit}`;
  }
  return `${Number(val.toPrecision(4))}${unit}`;
}

export const DifferentialEquationResultsTable: React.FC<
  DifferentialEquationResultsTableProps
> = ({ results, tables }) => {
  if (!results) return null;

  return (
    <div className="space-y-4">
      <div className="rounded-lg border border-border bg-card p-4 space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2 flex-wrap">
            <h4 className="font-semibold text-sm tracking-tight">ODE Solution Summary</h4>
            <Badge
              variant={results.solution_type_actual === "symbolic" ? "success" : "secondary"}
              className="text-[10px]"
            >
              {results.solution_type_actual === "symbolic"
                ? "Closed-Form Symbolic"
                : results.solution_type_requested === "symbolic"
                  ? "Symbolic Fallback → Numerical"
                  : "Numerical Solver"}
            </Badge>
            <Badge variant="outline" className="text-[10px]">
              Order {results.order}
            </Badge>
          </div>
          <span className="text-xs font-mono text-muted-foreground">
            [{fmtNum(results.t_start)}, {fmtNum(results.t_end)}] s ({results.range_source.replace(/_/g, " ")})
          </span>
        </div>

        <div className="space-y-2.5">
          <div className="rounded-md bg-muted/40 border border-border/60 p-3 overflow-x-auto overflow-y-hidden">
            <div className="text-[11px] font-medium text-muted-foreground mb-1">
              Differential Equation
            </div>
            <MathView latex={results.ode_expression.latex} displayMode={false} />
          </div>

          {results.symbolic_solution && (
            <div className="rounded-md bg-primary/5 border border-primary/25 p-3 overflow-x-auto overflow-y-hidden">
              <div className="text-[11px] font-medium text-muted-foreground mb-1">
                Analytical Solution y(t)
              </div>
              <MathView
                latex={`y(t) = ${results.symbolic_solution.latex}`}
                displayMode={false}
              />
            </div>
          )}
        </div>

        <div className="grid grid-cols-2 sm:grid-cols-3 gap-3 pt-1">
          <div className="rounded-md border border-border/60 p-2.5">
            <div className="text-[11px] font-medium text-muted-foreground">Peak |y(t)|</div>
            <div className="font-mono font-semibold text-sm mt-0.5">
              {fmtNum(results.peak_magnitude)}
            </div>
          </div>
          <div className="rounded-md border border-border/60 p-2.5">
            <div className="text-[11px] font-medium text-muted-foreground">Peak Time</div>
            <div className="font-mono font-semibold text-sm mt-0.5">
              {fmtNum(results.peak_at, " s")}
            </div>
          </div>
          <div className="rounded-md border border-border/60 p-2.5">
            <div className="text-[11px] font-medium text-muted-foreground">
              End Value y(t_end)
            </div>
            <div className="font-mono font-semibold text-sm mt-0.5">
              {fmtNum(results.final_value_in_window)}
            </div>
          </div>
        </div>
      </div>

      {tables.map((table) => (
        <div key={table.id} className="rounded-lg border border-border bg-card overflow-hidden">
          <div className="px-4 py-2.5 border-b border-border bg-muted/30 flex items-center justify-between">
            <h5 className="text-xs font-semibold tracking-tight">{table.title}</h5>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-xs">
              <thead className="bg-muted/40 border-b border-border">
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
