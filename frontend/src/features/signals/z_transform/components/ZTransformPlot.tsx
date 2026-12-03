import React, { useEffect, useRef } from "react";
// @ts-expect-error - plotly.js-basic-dist-min does not export default typed module
import Plotly from "plotly.js-basic-dist-min";
import { ZPoleZeroPlotData, ZSequencePlotData } from "@/api/types";
import { useTheme } from "@/context/ThemeContext";

interface ZTransformPlotProps {
  sequence: ZSequencePlotData | null;
  poleZero: ZPoleZeroPlotData | null;
  activeTab: "sequence" | "pole_zero";
}

function buildStemSegments(xs: number[], ys: number[]) {
  const sx: (number | null)[] = [];
  const sy: (number | null)[] = [];
  for (let i = 0; i < xs.length; i++) {
    sx.push(xs[i], xs[i], null);
    sy.push(0, ys[i], null);
  }
  return { sx, sy };
}

function circleCoords(radius: number, numPts: number = 180) {
  const xs: number[] = [];
  const ys: number[] = [];
  for (let i = 0; i <= numPts; i++) {
    const theta = (2 * Math.PI * i) / numPts;
    xs.push(radius * Math.cos(theta));
    ys.push(radius * Math.sin(theta));
  }
  return { xs, ys };
}

export const ZTransformPlot: React.FC<ZTransformPlotProps> = ({
  sequence,
  poleZero,
  activeTab,
}) => {
  const containerRef = useRef<HTMLDivElement>(null);
  const { resolvedTheme, getAccentHex } = useTheme();

  useEffect(() => {
    const el = containerRef.current;
    if (!el) return;

    const isDark = resolvedTheme === "dark";
    const accentHex = getAccentHex();
    const textColor = isDark ? "#e4e4e7" : "#18181b";
    const gridColor = isDark ? "rgba(255,255,255,0.10)" : "rgba(0,0,0,0.08)";
    const zeroLineColor = isDark ? "rgba(255,255,255,0.32)" : "rgba(0,0,0,0.32)";

    const baseLayout = {
      autosize: true,
      height: 380,
      margin: { t: 32, r: 24, b: 50, l: 60 },
      paper_bgcolor: "transparent",
      plot_bgcolor: "transparent",
      font: { color: textColor, family: "Inter, system-ui, sans-serif" },
      hovermode: "closest",
      hoverlabel: {
        bgcolor: isDark ? "#18181b" : "#ffffff",
        bordercolor: isDark ? "#3f3f46" : "#d4d4d8",
        font: { color: isDark ? "#f4f4f5" : "#18181b", size: 12 },
      },
      legend: {
        orientation: "h",
        y: 1.09,
        x: 0,
        font: { size: 11, color: textColor },
      },
    };

    if (activeTab === "sequence") {
      if (!sequence || sequence.n.length === 0) {
        Plotly.purge(el);
        return;
      }

      const { sx, sy } = buildStemSegments(sequence.n, sequence.values);
      const traces = [
        {
          x: sx,
          y: sy,
          type: "scatter",
          mode: "lines",
          showlegend: false,
          hoverinfo: "skip",
          line: { color: accentHex, width: 2 },
        },
        {
          x: sequence.n,
          y: sequence.values,
          type: "scatter",
          mode: "markers",
          name: "x[n]",
          marker: { color: accentHex, size: 7.5 },
          hovertemplate: "<b>x[%{x}]</b> = %{y:.4g}<extra></extra>",
        },
      ];

      Plotly.react(
        el,
        traces,
        {
          ...baseLayout,
          xaxis: {
            title: { text: "Sample Index n", font: { size: 12, color: textColor } },
            gridcolor: gridColor,
            zerolinecolor: zeroLineColor,
            tickfont: { color: textColor, size: 11 },
            ...(sequence.n.length <= 30 ? { dtick: 1 } : {}),
          },
          yaxis: {
            title: { text: "x[n]", font: { size: 12, color: textColor } },
            gridcolor: gridColor,
            zerolinecolor: zeroLineColor,
            tickfont: { color: textColor, size: 11 },
          },
        },
        { responsive: true, displaylogo: false }
      );
    } else {
      if (!poleZero) {
        Plotly.purge(el);
        return;
      }

      const unit = circleCoords(1.0);
      const traces: Record<string, unknown>[] = [
        {
          x: unit.xs,
          y: unit.ys,
          type: "scatter",
          mode: "lines",
          name: "Unit Circle |z| = 1",
          line: {
            color: isDark ? "rgba(161,161,170,0.6)" : "rgba(100,116,139,0.6)",
            width: 1.5,
            dash: "dash",
          },
          hoverinfo: "skip",
        },
      ];

      if (poleZero.roc_radius !== null && poleZero.roc_radius > 0) {
        const rocC = circleCoords(poleZero.roc_radius);
        traces.push({
          x: rocC.xs,
          y: rocC.ys,
          type: "scatter",
          mode: "lines",
          name: `ROC |z| > ${Number(poleZero.roc_radius.toPrecision(3))}`,
          line: { color: "#10b981", width: 1.6, dash: "dot" },
          hoverinfo: "skip",
        });
      }

      if (poleZero.poles.length > 0) {
        traces.push({
          x: poleZero.poles.map((p) => p.re),
          y: poleZero.poles.map((p) => p.im),
          type: "scatter",
          mode: "markers",
          name: "Poles",
          marker: { symbol: "x", size: 11, color: "#ef4444", line: { width: 2 } },
          hovertemplate: "<b>Pole</b><br>Re: %{x:.4g}<br>Im: %{y:.4g}<extra></extra>",
        });
      }

      if (poleZero.zeros.length > 0) {
        traces.push({
          x: poleZero.zeros.map((z) => z.re),
          y: poleZero.zeros.map((z) => z.im),
          type: "scatter",
          mode: "markers",
          name: "Zeros",
          marker: {
            symbol: "circle-open",
            size: 11,
            color: accentHex,
            line: { width: 2.2, color: accentHex },
          },
          hovertemplate: "<b>Zero</b><br>Re: %{x:.4g}<br>Im: %{y:.4g}<extra></extra>",
        });
      }

      const maxExtent = Math.max(
        1.35,
        poleZero.roc_radius ? poleZero.roc_radius * 1.25 : 1.35,
        ...poleZero.poles.map((p) => Math.max(Math.abs(p.re), Math.abs(p.im)) * 1.25),
        ...poleZero.zeros.map((z) => Math.max(Math.abs(z.re), Math.abs(z.im)) * 1.25)
      );

      Plotly.react(
        el,
        traces,
        {
          ...baseLayout,
          xaxis: {
            title: { text: "Re(z)", font: { size: 12, color: textColor } },
            range: [-maxExtent, maxExtent],
            gridcolor: gridColor,
            zerolinecolor: zeroLineColor,
            tickfont: { color: textColor, size: 11 },
          },
          yaxis: {
            title: { text: "Im(z)", font: { size: 12, color: textColor } },
            range: [-maxExtent, maxExtent],
            scaleanchor: "x",
            scaleratio: 1,
            gridcolor: gridColor,
            zerolinecolor: zeroLineColor,
            tickfont: { color: textColor, size: 11 },
          },
        },
        { responsive: true, displaylogo: false }
      );
    }

    return () => {
      if (el) Plotly.purge(el);
    };
  }, [sequence, poleZero, activeTab, resolvedTheme, getAccentHex]);

  const hasData =
    activeTab === "sequence"
      ? Boolean(sequence && sequence.n.length > 0)
      : Boolean(poleZero);

  if (!hasData) {
    return (
      <div className="flex items-center justify-center h-[300px] text-sm text-muted-foreground">
        Configure x[n] or X(z) and click Calculate Z-Transform to inspect sequence and unit-circle plot.
      </div>
    );
  }

  return <div ref={containerRef} className="w-full" />;
};
