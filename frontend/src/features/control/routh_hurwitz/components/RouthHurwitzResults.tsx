import React from "react";
import { ShieldCheck, ShieldAlert, AlertTriangle } from "lucide-react";
import { RouthHurwitzResults as RouthResultsType, TableWrapper } from "@/api/types";
import { Badge } from "@/components/ui/badge";
import { MathView } from "@/components/math/MathView";

interface RouthHurwitzResultsProps {
  results: RouthResultsType | null;
  tables?: TableWrapper[];
}

function formatCell(val: unknown): string {
  if (val === null || val === undefined) return "—";
  if (typeof val === "string") return val;
  if (typeof val === "number") {
    if (Math.abs(val) < 1e-12) return "0";
    if (Math.abs(val - Math.round(val)) < 1e-7 && Math.abs(val) < 1e9) {
      return String(Math.round(val));
    }
    if (Math.abs(val) < 0.001 || Math.abs(val) >= 1_000_000) {
      return val.toExponential(3);
    }
    return Number(val.toPrecision(5)).toString();
  }
  return String(val);
}

export const RouthHurwitzResults: React.FC<RouthHurwitzResultsProps> = ({
  results,
  tables = [],
}) => {
  if (!results) return null;

  const {
    characteristic_target,
    characteristic_polynomial,
    stability_status,
    sign_changes,
    rhp_root_count,
    lhp_root_count,
    jw_root_count,
    special_cases,
    first_column,
    auxiliary_polynomials,
  } = results;

  const routhTable = tables.find((t) => t.id === "routh-array");

  const bannerConfig =
    stability_status === "stable"
      ? {
          containerClass:
            "border-emerald-500/40 bg-emerald-500/10 text-emerald-950 dark:text-emerald-200",
          icon: <ShieldCheck className="h-6 w-6 text-emerald-600 dark:text-emerald-400 shrink-0" />,
          title: "System is Stable",
          badgeVariant: "success" as const,
          badgeLabel: "Stable",
          subtitle: "No first-column sign changes and all roots lie strictly in the open left-half plane.",
        }
      : stability_status === "marginally_stable"
        ? {
            containerClass:
              "border-amber-500/40 bg-amber-500/10 text-amber-950 dark:text-amber-200",
            icon: <AlertTriangle className="h-6 w-6 text-amber-600 dark:text-amber-400 shrink-0" />,
            title: "System is Marginally Stable",
            badgeVariant: "warning" as const,
            badgeLabel: "Marginally Stable",
            subtitle: `0 RHP roots with ${jw_root_count} simple root(s) on the jω-axis.`,
          }
        : {
            containerClass:
              "border-destructive/40 bg-destructive/10 text-destructive dark:text-destructive-foreground",
            icon: <ShieldAlert className="h-6 w-6 text-destructive shrink-0" />,
            title: "System is Unstable",
            badgeVariant: "destructive" as const,
            badgeLabel: "Unstable",
            subtitle:
              rhp_root_count > 0
                ? `${sign_changes} first-column sign change(s) indicating ${rhp_root_count} root(s) in the right-half plane.`
                : "Repeated root(s) lie on the imaginary axis.",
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
                {characteristic_target === "closed_loop" ? "D(s) + N(s) = 0" : "D(s) = 0"}
              </Badge>
            </div>
            <p className="text-xs text-muted-foreground mt-0.5">{bannerConfig.subtitle}</p>
          </div>
        </div>

        <div className="flex items-center gap-4 text-xs font-mono self-end sm:self-center border-t sm:border-t-0 sm:border-l pt-2 sm:pt-0 sm:pl-4 border-border">
          <div>
            <span className="text-[10px] text-muted-foreground uppercase block font-sans">
              Sign Changes
            </span>
            <span className="font-bold">{sign_changes}</span>
          </div>
          <div>
            <span className="text-[10px] text-muted-foreground uppercase block font-sans">
              RHP
            </span>
            <span className={`font-bold ${rhp_root_count > 0 ? "text-destructive" : ""}`}>
              {rhp_root_count}
            </span>
          </div>
          <div>
            <span className="text-[10px] text-muted-foreground uppercase block font-sans">
              jω-Axis
            </span>
            <span className="font-bold">{jw_root_count}</span>
          </div>
          <div>
            <span className="text-[10px] text-muted-foreground uppercase block font-sans">
              LHP
            </span>
            <span className="font-bold">{lhp_root_count}</span>
          </div>
        </div>
      </div>

      {/* Characteristic Equation & Special Cases */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
        <div className="rounded-lg border bg-card p-3.5 space-y-1.5">
          <span className="text-[11px] font-semibold text-muted-foreground uppercase tracking-wider block">
            Characteristic Equation
          </span>
          <div className="min-h-[36px] flex items-center text-foreground overflow-x-auto">
            <MathView latex={`${characteristic_polynomial.latex} = 0`} />
          </div>
        </div>

        <div className="rounded-lg border bg-card p-3.5 space-y-2">
          <span className="text-[11px] font-semibold text-muted-foreground uppercase tracking-wider block">
            Special Cases Encountered
          </span>
          {special_cases.length === 0 ? (
            <p className="text-xs text-muted-foreground">None (standard Routh array)</p>
          ) : (
            <div className="flex flex-wrap gap-1.5">
              {special_cases.includes("zero_in_first_column") && (
                <Badge variant="warning" className="text-[10px]">
                  Case 1: Zero in First Column (ε → 0⁺)
                </Badge>
              )}
              {special_cases.includes("row_of_zeros") && (
                <Badge variant="warning" className="text-[10px]">
                  Case 2: Row of Zeros (Auxiliary A(s))
                </Badge>
              )}
            </div>
          )}

          {auxiliary_polynomials.length > 0 && (
            <div className="pt-1 border-t border-border/50 space-y-1">
              <span className="text-[10px] text-muted-foreground font-semibold block">
                Auxiliary Polynomial(s):
              </span>
              {auxiliary_polynomials.map((aux, idx) => (
                <div key={idx} className="text-xs flex items-center gap-2 overflow-x-auto">
                  <span className="font-mono text-muted-foreground text-[11px]">
                    ({aux.row_label}):
                  </span>
                  <MathView latex={`A(s) = ${aux.latex}`} />
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      {/* Routh Array Table */}
      {routhTable && (
        <div className="rounded-lg border bg-card overflow-hidden">
          <div className="px-3.5 py-2.5 border-b bg-muted/30 flex items-center justify-between">
            <span className="text-xs font-semibold text-foreground">{routhTable.title}</span>
            <span className="text-[11px] text-muted-foreground">
              First column signs govern RHP root count
            </span>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-xs text-left">
              <thead className="bg-muted/20 text-[11px] text-muted-foreground border-b">
                <tr>
                  {routhTable.columns.map((col) => (
                    <th key={col.key} className="py-2 px-3 font-semibold whitespace-nowrap">
                      {col.label}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-border/50 font-mono text-[11px]">
                {routhTable.rows.map((row, rIdx) => {
                  const prevSign =
                    rIdx > 0 && typeof first_column[rIdx - 1] === "number"
                      ? Math.sign(first_column[rIdx - 1] as number)
                      : 0;
                  const currSign =
                    typeof first_column[rIdx] === "number"
                      ? Math.sign(first_column[rIdx] as number)
                      : 0;
                  const hasSignFlip =
                    rIdx > 0 && prevSign !== 0 && currSign !== 0 && prevSign !== currSign;

                  return (
                    <tr key={rIdx} className="hover:bg-muted/20">
                      {routhTable.columns.map((col) => {
                        const val = row[col.key];
                        if (col.key === "row_label") {
                          return (
                            <td
                              key={col.key}
                              className="py-2 px-3 font-semibold text-muted-foreground bg-muted/10 whitespace-nowrap"
                            >
                              {String(val ?? "")}
                            </td>
                          );
                        }
                        if (col.key === "c0") {
                          return (
                            <td
                              key={col.key}
                              className={`py-2 px-3 font-bold whitespace-nowrap ${
                                hasSignFlip
                                  ? "text-destructive bg-destructive/10"
                                  : "text-foreground bg-primary/5"
                              }`}
                            >
                              {formatCell(val)}
                              {hasSignFlip && (
                                <span className="ml-1.5 text-[10px] font-sans text-destructive">
                                  (sign flip)
                                </span>
                              )}
                            </td>
                          );
                        }
                        if (col.key === "special_case") {
                          return (
                            <td
                              key={col.key}
                              className="py-2 px-3 font-sans text-[11px] text-amber-600 dark:text-amber-400 whitespace-nowrap"
                            >
                              {val ? String(val) : "—"}
                            </td>
                          );
                        }
                        return (
                          <td key={col.key} className="py-2 px-3 whitespace-nowrap">
                            {formatCell(val)}
                          </td>
                        );
                      })}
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

