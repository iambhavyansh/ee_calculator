import React from "react";
import { LaplaceResults, TableWrapper } from "@/api/types";
import { Badge } from "@/components/ui/badge";
import { MathView } from "@/components/math/MathView";

interface LaplaceResultsTableProps {
  results: LaplaceResults | null;
  tables: TableWrapper[];
}

function fmtVal(val: number | null | undefined): string {
  if (val === null || val === undefined) return "N/A";
  if (Math.abs(val) < 1e-10) return "0";
  if (Math.abs(val) < 0.001 || Math.abs(val) >= 1_000_000) {
    return val.toExponential(3);
  }
  return String(Number(val.toPrecision(4)));
}

export const LaplaceResultsTable: React.FC<LaplaceResultsTableProps> = ({
  results,
  tables,
}) => {
  if (!results) return null;

  const isForward = results.operation === "forward";

  return (
    <div className="space-y-4">
      <div className="rounded-lg border border-border bg-card p-4 space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <h4 className="font-semibold text-sm tracking-tight">Symbolic Transform Result</h4>
            <Badge variant="outline" className="text-[10px]">
              {isForward ? "Forward L{x(t)}" : "Inverse L⁻¹{X(s)}"}
            </Badge>
          </div>
          {results.roc && (
            <Badge variant="secondary" className="text-[10px] font-mono">
              ROC: {results.roc.condition}
            </Badge>
          )}
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
          <div className="rounded-md bg-muted/40 border border-border/60 p-3 overflow-x-auto overflow-y-hidden">
            <div className="text-[11px] font-medium text-muted-foreground mb-1.5">
              {isForward ? "Input x(t)" : "Input X(s)"}
            </div>
            <MathView
              latex={
                isForward
                  ? `x(t) = ${results.input_expression.latex}`
                  : `X(s) = ${results.input_expression.latex}`
              }
              displayMode={false}
            />
          </div>

          <div className="rounded-md bg-primary/5 border border-primary/25 p-3 overflow-x-auto overflow-y-hidden">
            <div className="text-[11px] font-medium text-muted-foreground mb-1.5">
              {isForward ? "Transform X(s)" : "Inverse x(t)"}
            </div>
            {results.output_expression ? (
              <MathView
                latex={
                  isForward
                    ? `X(s) = ${results.output_expression.latex}`
                    : `x(t) = ${results.output_expression.latex}`
                }
                displayMode={false}
              />
            ) : (
              <span className="text-xs text-muted-foreground">No closed-form transform found.</span>
            )}
          </div>
        </div>

        {results.partial_fraction_latex && (
          <div className="rounded-md bg-muted/30 border border-border/60 p-3 overflow-x-auto overflow-y-hidden">
            <div className="text-[11px] font-medium text-muted-foreground mb-1.5">
              Partial Fraction Expansion
            </div>
            <MathView latex={`X(s) = ${results.partial_fraction_latex}`} displayMode={false} />
          </div>
        )}

        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 pt-1">
          <div className="rounded-md border border-border/60 p-2.5">
            <div className="text-[11px] font-medium text-muted-foreground">
              ROC
            </div>
            <div className="font-mono font-semibold text-xs mt-1">
              {results.roc ? results.roc.condition : "Unknown"}
            </div>
          </div>
          <div className="rounded-md border border-border/60 p-2.5">
            <div className="text-[11px] font-medium text-muted-foreground">
              Initial Value x(0⁺)
            </div>
            <div className="font-mono font-semibold text-sm mt-0.5">
              {fmtVal(results.initial_value)}
            </div>
          </div>
          <div className="rounded-md border border-border/60 p-2.5">
            <div className="text-[11px] font-medium text-muted-foreground">
              Final Value x(∞)
            </div>
            <div className="font-mono font-semibold text-sm mt-0.5">
              {fmtVal(results.final_value)}
            </div>
          </div>
          <div className="rounded-md border border-border/60 p-2.5">
            <div className="text-[11px] font-medium text-muted-foreground">
              Poles / Zeros
            </div>
            <div className="font-mono font-semibold text-sm mt-0.5">
              {results.poles.length} / {results.zeros.length}
            </div>
          </div>
        </div>
      </div>

      {tables.map((table) => (
        <div key={table.id} className="rounded-lg border border-border bg-card overflow-hidden">
          <div className="px-4 py-2.5 border-b border-border bg-muted/30 flex items-center justify-between">
            <h5 className="text-xs font-semibold tracking-tight">{table.title}</h5>
            <span className="text-[11px] text-muted-foreground font-mono">
              {table.rows.length} entries
            </span>
          </div>
          <div className="max-h-60 overflow-y-auto">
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

