import React from "react";
import { SamplingResults, TableWrapper } from "@/api/types";
import { Badge } from "@/components/ui/badge";
import { MathView } from "@/components/math/MathView";

interface SamplingResultsTableProps {
  results: SamplingResults | null;
  tables: TableWrapper[];
}

function fmtNum(val: number | null | undefined, unit: string = ""): string {
  if (val === null || val === undefined) return "Omitted / Unknown";
  if (Math.abs(val) < 1e-12) return `0${unit}`;
  if (Math.abs(val) < 0.001 || Math.abs(val) >= 1_000_000) {
    return `${val.toExponential(3)}${unit}`;
  }
  return `${Number(val.toPrecision(4))}${unit}`;
}

const STATUS_BADGE: Record<
  SamplingResults["rate_status"],
  { label: string; variant: "success" | "warning" | "destructive" | "outline" }
> = {
  adequate: { label: "Adequate (f_s > 2 f_max)", variant: "success" },
  critical: { label: "Critical Boundary (f_s = 2 f_max)", variant: "warning" },
  undersampled: { label: "Undersampled (f_s < 2 f_max)", variant: "destructive" },
  indeterminate: { label: "Frequency Content Indeterminate", variant: "outline" },
};

export const SamplingResultsTable: React.FC<SamplingResultsTableProps> = ({
  results,
  tables,
}) => {
  if (!results) return null;

  const badge = STATUS_BADGE[results.rate_status];

  return (
    <div className="space-y-4">
      <div className="rounded-lg border border-border bg-card p-4 space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2 flex-wrap">
            <h4 className="font-semibold text-sm tracking-tight">Sampling & Nyquist Analysis</h4>
            <Badge variant={badge.variant} className="text-[10px]">
              {badge.label}
            </Badge>
          </div>
          <span className="text-xs font-mono text-muted-foreground">
            {results.num_samples} samples · T_s = {fmtNum(results.sampling_period_s, " s")}
          </span>
        </div>

        <div className="rounded-md bg-muted/40 border border-border/60 p-3 overflow-x-auto overflow-y-hidden">
          <div className="text-[11px] font-medium text-muted-foreground mb-1">
            Analyzed Signal x(t)
          </div>
          <MathView latex={`x(t) = ${results.expression.latex}`} displayMode={false} />
        </div>

        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 pt-1">
          <div className="rounded-md border border-border/60 p-2.5">
            <div className="text-[11px] font-medium text-muted-foreground">
              Max Bandwidth f_max
            </div>
            <div className="font-mono font-semibold text-sm mt-0.5">
              {fmtNum(results.f_max_hz, " Hz")}
            </div>
          </div>
          <div className="rounded-md border border-border/60 p-2.5">
            <div className="text-[11px] font-medium text-muted-foreground">
              Nyquist Rate (2 f_max)
            </div>
            <div className="font-mono font-semibold text-sm mt-0.5">
              {fmtNum(results.nyquist_rate_hz, " Hz")}
            </div>
          </div>
          <div className="rounded-md border border-border/60 p-2.5">
            <div className="text-[11px] font-medium text-muted-foreground">
              Supplied f_s
            </div>
            <div className="font-mono font-semibold text-sm mt-0.5">
              {fmtNum(results.sampling_rate_hz, " Hz")}
            </div>
          </div>
          <div className="rounded-md border border-border/60 p-2.5">
            <div className="text-[11px] font-medium text-muted-foreground">
              Ratio f_s / f_Nyquist
            </div>
            <div className="font-mono font-semibold text-sm mt-0.5">
              {results.oversampling_ratio !== null ? `${fmtNum(results.oversampling_ratio)}×` : "—"}
            </div>
          </div>
        </div>

        {results.detected_frequencies_hz.length > 0 && (
          <div className="flex flex-wrap items-center gap-1.5 text-xs pt-1">
            <span className="text-muted-foreground">Detected components:</span>
            {results.detected_frequencies_hz.map((f) => (
              <Badge key={f} variant="secondary" className="text-[10px] font-mono">
                {f} Hz
              </Badge>
            ))}
          </div>
        )}
      </div>

      {tables.map((table) => (
        <div key={table.id} className="rounded-lg border border-border bg-card overflow-hidden">
          <div className="px-4 py-2.5 border-b border-border bg-muted/30 flex items-center justify-between">
            <h5 className="text-xs font-semibold tracking-tight">{table.title}</h5>
            <span className="text-[11px] text-muted-foreground font-mono">
              {table.rows.length} rows
            </span>
          </div>
          <div className="max-h-56 overflow-y-auto">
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
