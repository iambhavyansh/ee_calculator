import React, { useState } from "react";
import { ComplexNumber } from "@/api/types";

export type ComplexFormat = "rect" | "polar";
export type AngleUnit = "deg" | "rad";

export interface ComplexNumberViewProps {
  number: ComplexNumber;
  format?: ComplexFormat;
  angleUnit?: AngleUnit;
  precision?: number;
}

export const ComplexNumberView: React.FC<ComplexNumberViewProps> = ({
  number,
  format = "rect",
  angleUnit = "deg",
  precision = 3,
}) => {
  return <span>{formatComplexNumber(number, format, angleUnit, precision)}</span>;
};

export function formatComplexNumber(
  c: ComplexNumber,
  format: ComplexFormat = "rect",
  angleUnit: AngleUnit = "deg",
  precision: number = 3
): string {
  const { re, im } = c;

  if (format === "polar") {
    const r = Math.sqrt(re * re + im * im);
    let theta = Math.atan2(im, re); // radians in [-pi, pi]
    if (angleUnit === "deg") {
      theta = (theta * 180) / Math.PI;
      return `${r.toFixed(precision)} ∠ ${theta.toFixed(precision)}°`;
    }
    return `${r.toFixed(precision)} ∠ ${theta.toFixed(precision)} rad`;
  }

  // Rectangular format
  const reStr = re.toFixed(precision);
  if (Math.abs(im) < 1e-6) return reStr;
  const sign = im >= 0 ? "+" : "-";
  const imStr = Math.abs(im).toFixed(precision);
  return `${reStr} ${sign} ${imStr}j`;
}

interface ComplexListProps {
  title: string;
  items: ComplexNumber[];
  emptyMessage?: string;
  highlightRhp?: boolean;
}

export const ComplexListWithConverter: React.FC<ComplexListProps> = ({
  title,
  items,
  emptyMessage = "None",
  highlightRhp = true,
}) => {
  const [format, setFormat] = useState<ComplexFormat>("rect");
  const [angleUnit, setAngleUnit] = useState<AngleUnit>("deg");

  return (
    <div className="rounded-lg border bg-card p-3 space-y-2">
      <div className="flex items-center justify-between border-b pb-1.5">
        <span className="font-semibold text-foreground text-xs">
          {title} ({items.length})
        </span>

        {/* Converter Toggles */}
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
              <div className="flex rounded border p-0.5 bg-muted/40 animate-in fade-in-50">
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
          {items.map((item, idx) => {
            const isUnstable = highlightRhp && item.re > 1e-6;
            return (
              <div
                key={idx}
                className="flex items-center justify-between py-0.5 border-b border-border/40 font-mono text-[11px]"
              >
                <span className="text-muted-foreground">#{idx + 1}</span>
                <span className={isUnstable ? "text-destructive font-semibold" : "text-foreground"}>
                  {formatComplexNumber(item, format, angleUnit)}
                </span>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
};
