import React from "react";
import { TableWrapper, WaveformResults } from "@/api/types";
import { Badge } from "@/components/ui/badge";
import { MathView } from "@/components/math/MathView";

interface WaveformResultsTableProps {
  results: WaveformResults | null;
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

export const WaveformResultsTable: React.FC<WaveformResultsTableProps> = ({
  results,
  tables,
}) => {
  if (!results) return null;

  return (
    <div className="space-y-4">
      <div className="rounded-lg border border-border bg-card p-4 space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <h4 className="font-semibold text-sm tracking-tight">Waveform Metrics</h4>
            <Badge variant="outline" className="text-[10px] capitalize">
              {results.waveform_type.replace("_", " ")}
            </Badge>
          </div>
          <span className="text-xs font-mono text-muted-foreground">
            [{fmtNum(results.t_start)}, {fmtNum(results.t_end)}] s · dt = {fmtNum(results.dt, " s")}
            {results.period_s !== null ? ` · T = ${fmtNum(results.period_s, " s")}` : ""}
          </span>
        </div>

        <div className="rounded-md bg-muted/40 border border-border/60 p-3 overflow-x-auto overflow-y-hidden">
          <div className="text-[11px] font-medium text-muted-foreground mb-1">
            Waveform Definition
          </div>
          <MathView latex={results.expression.latex} displayMode={false} />
        </div>

        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 pt-1">
          <div className="rounded-md border border-border/60 p-2.5">
            <div className="text-[11px] font-medium text-muted-foreground">RMS Value</div>
            <div className="font-mono font-semibold text-sm mt-0.5">
              {fmtNum(results.rms_value)}
            </div>
          </div>
          <div className="rounded-md border border-border/60 p-2.5">
            <div className="text-[11px] font-medium text-muted-foreground">Mean Value</div>
            <div className="font-mono font-semibold text-sm mt-0.5">
              {fmtNum(results.mean_value)}
            </div>
          </div>
          <div className="rounded-md border border-border/60 p-2.5">
            <div className="text-[11px] font-medium text-muted-foreground">Peak-to-Peak</div>
            <div className="font-mono font-semibold text-sm mt-0.5">
              {fmtNum(results.peak_to_peak)}
            </div>
          </div>
          <div className="rounded-md border border-border/60 p-2.5">
            <div className="text-[11px] font-medium text-muted-foreground">
              {results.line_to_line_rms !== null ? "Line-to-Line RMS" : "Crest Factor"}
            </div>
            <div className="font-mono font-semibold text-sm mt-0.5">
              {results.line_to_line_rms !== null
                ? fmtNum(results.line_to_line_rms)
                : fmtNum(results.crest_factor)}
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
                      className="text-left px-3 py-2 font-medium text-muted-foreground"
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
