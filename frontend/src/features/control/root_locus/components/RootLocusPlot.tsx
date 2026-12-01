import React, { useEffect, useRef } from "react";
// @ts-expect-error - plotly.js-basic-dist-min does not export default typed module
import Plotly from "plotly.js-basic-dist-min";
import { RootLocusPlotData } from "@/api/types";
import { useTheme } from "@/context/ThemeContext";

interface RootLocusPlotProps {
  plotData: RootLocusPlotData | null;
}

const BRANCH_PALETTE = [
  "#06b6d4",
  "#10b981",
  "#f59e0b",
  "#ec4899",
  "#8b5cf6",
  "#14b8a6",
  "#f97316",
];

export const RootLocusPlot: React.FC<RootLocusPlotProps> = ({ plotData }) => {
  const containerRef = useRef<HTMLDivElement>(null);
  const { resolvedTheme, getAccentHex } = useTheme();

  useEffect(() => {
    if (!containerRef.current) return;

    if (!plotData) {
      Plotly.purge(containerRef.current);
      return;
    }

    const isDark = resolvedTheme === "dark";
    const accentHex = getAccentHex();
    const textColor = isDark ? "#e5e7eb" : "#1f2937";
    const gridColor = isDark ? "rgba(255, 255, 255, 0.12)" : "rgba(0, 0, 0, 0.1)";
    const zeroLineColor = isDark ? "rgba(255, 255, 255, 0.35)" : "rgba(0, 0, 0, 0.4)";

    const {
      domain,
      gains,
      branches,
      open_loop_poles,
      open_loop_zeros,
      asymptotes,
      breakaway_points,
      stability_boundary_crossings,
    } = plotData;
    const isDiscrete = domain === "discrete";

    // Compute balanced axis bounds from poles, zeros, and locus branches
    const reVals: number[] = [];
    const imAbsVals: number[] = [];

    open_loop_poles.forEach((p) => {
      reVals.push(p.re);
      imAbsVals.push(Math.abs(p.im));
    });
    open_loop_zeros.forEach((z) => {
      reVals.push(z.re);
      imAbsVals.push(Math.abs(z.im));
    });
    branches.forEach((b) => {
      b.real.forEach((r, idx) => {
        const im = b.imag[idx];
        if (r !== null && im !== null && Math.abs(r) < 1e4 && Math.abs(im) < 1e4) {
          reVals.push(r);
          imAbsVals.push(Math.abs(im));
        }
      });
    });

    if (isDiscrete) {
      reVals.push(-1.3, 1.3);
      imAbsVals.push(1.3);
    } else {
      reVals.push(-1.0, 1.0);
      imAbsVals.push(1.0);
    }

    const minRe = Math.min(...reVals);
    const maxRe = Math.max(...reVals);
    const maxIm = Math.max(...imAbsVals, 1.0);
    const reSpan = Math.max(maxRe - minRe, 2.0);
    const xRange = [minRe - reSpan * 0.18, maxRe + reSpan * 0.18];
    const yRange = [-(maxIm * 1.25), maxIm * 1.25];

    const traces: any[] = [];
    const shapes: any[] = [];

    // Background stability boundary
    if (isDiscrete) {
      const theta = Array.from({ length: 201 }, (_, i) => (i / 200) * 2 * Math.PI);
      traces.push({
        x: theta.map((t) => Math.cos(t)),
        y: theta.map((t) => Math.sin(t)),
        type: "scatter",
        mode: "lines",
        name: "Unit Circle (|z| = 1)",
        line: {
          color: isDark ? "rgba(52, 211, 153, 0.55)" : "rgba(5, 150, 105, 0.55)",
          width: 1.5,
          dash: "dash",
        },
        hoverinfo: "name",
      });
      shapes.push({
        type: "circle",
        xref: "x",
        yref: "y",
        x0: -1,
        y0: -1,
        x1: 1,
        y1: 1,
        fillcolor: isDark ? "rgba(16, 185, 129, 0.06)" : "rgba(16, 185, 129, 0.05)",
        line: { width: 0 },
        layer: "below",
      });
    } else {
      shapes.push({
        type: "rect",
        xref: "x",
        yref: "paper",
        x0: xRange[0] - reSpan,
        x1: 0,
        y0: 0,
        y1: 1,
        fillcolor: isDark ? "rgba(16, 185, 129, 0.05)" : "rgba(16, 185, 129, 0.04)",
        line: { width: 0 },
        layer: "below",
      });
      shapes.push({
        type: "line",
        xref: "x",
        yref: "paper",
        x0: 0,
        x1: 0,
        y0: 0,
        y1: 1,
        line: {
          color: isDark ? "rgba(52, 211, 153, 0.45)" : "rgba(5, 150, 105, 0.45)",
          width: 1.2,
          dash: "dot",
        },
      });
    }

    // Asymptote rays
    if (asymptotes.count > 0 && asymptotes.centroid !== null) {
      const rayLength = Math.max(reSpan, maxIm * 2) * 1.4;
      asymptotes.angles_deg.forEach((deg, idx) => {
        const rad = (deg * Math.PI) / 180;
        const x0 = asymptotes.centroid as number;
        const x1 = x0 + rayLength * Math.cos(rad);
        const y1 = rayLength * Math.sin(rad);
        traces.push({
          x: [x0, x1],
          y: [0, y1],
          type: "scatter",
          mode: "lines",
          name: idx === 0 ? "Asymptotes" : `Asymptote ${idx + 1}`,
          showlegend: idx === 0,
          legendgroup: "asymptotes",
          line: {
            color: isDark ? "rgba(161, 161, 170, 0.45)" : "rgba(113, 113, 122, 0.45)",
            width: 1.2,
            dash: "dashdot",
          },
          hoverinfo: "skip",
        });
      });
    }

    // Locus branches
    branches.forEach((b, idx) => {
      const color = idx === 0 ? accentHex : BRANCH_PALETTE[(idx - 1) % BRANCH_PALETTE.length];
      const validX: number[] = [];
      const validY: number[] = [];
      const validK: number[] = [];

      b.real.forEach((re, i) => {
        const im = b.imag[i];
        const k = gains[i];
        if (re !== null && im !== null) {
          validX.push(re);
          validY.push(im);
          validK.push(k ?? 0);
        }
      });

      traces.push({
        x: validX,
        y: validY,
        customdata: validK,
        type: "scatter",
        mode: "lines",
        name: `Branch ${idx + 1}`,
        line: { color, width: 2.3 },
        hovertemplate: `<b>Branch ${idx + 1}</b><br>Real: %{x:.4f}<br>Imag: %{y:.4f}j<br>Gain K: %{customdata:.4g}<extra></extra>`,
      });
    });

    // Open-loop poles (×)
    if (open_loop_poles.length > 0) {
      traces.push({
        x: open_loop_poles.map((p) => p.re),
        y: open_loop_poles.map((p) => p.im),
        type: "scatter",
        mode: "markers",
        name: "Open-Loop Poles",
        marker: {
          color: isDark ? "#f87171" : "#dc2626",
          size: 10,
          symbol: "x",
          line: { width: 2 },
        },
        hovertemplate: "<b>Open-Loop Pole (K=0)</b><br>Real: %{x:.4f}<br>Imag: %{y:.4f}j<extra></extra>",
      });
    }

    // Open-loop zeros (○)
    if (open_loop_zeros.length > 0) {
      traces.push({
        x: open_loop_zeros.map((z) => z.re),
        y: open_loop_zeros.map((z) => z.im),
        type: "scatter",
        mode: "markers",
        name: "Open-Loop Zeros",
        marker: {
          color: "rgba(0,0,0,0)",
          size: 11,
          symbol: "circle-open",
          line: { color: isDark ? "#38bdf8" : "#0284c7", width: 2.2 },
        },
        hovertemplate: "<b>Open-Loop Zero (K→∞)</b><br>Real: %{x:.4f}<br>Imag: %{y:.4f}j<extra></extra>",
      });
    }

    // Breakaway / break-in points
    if (breakaway_points.length > 0) {
      traces.push({
        x: breakaway_points.map((bp) => bp.point.re),
        y: breakaway_points.map((bp) => bp.point.im),
        customdata: breakaway_points.map((bp) => bp.gain),
        type: "scatter",
        mode: "markers",
        name: "Breakaway / Break-in",
        marker: {
          color: "#f59e0b",
          size: 9,
          symbol: "diamond",
          line: { color: isDark ? "#ffffff" : "#78350f", width: 1.5 },
        },
        hovertemplate:
          "<b>Breakaway / Break-in</b><br>Real: %{x:.4f}<br>Imag: %{y:.4f}j<br>Gain K: %{customdata:.4g}<extra></extra>",
      });
    }

    // Stability boundary crossings
    if (stability_boundary_crossings.length > 0) {
      traces.push({
        x: stability_boundary_crossings.map((c) => c.point.re),
        y: stability_boundary_crossings.map((c) => c.point.im),
        customdata: stability_boundary_crossings.map((c) => c.gain),
        type: "scatter",
        mode: "markers",
        name: isDiscrete ? "Unit-Circle Crossing" : "jω-Axis Crossing",
        marker: {
          color: "#10b981",
          size: 10,
          symbol: "star",
          line: { color: isDark ? "#ffffff" : "#064e3b", width: 1.5 },
        },
        hovertemplate: `<b>${
          isDiscrete ? "Unit-Circle Crossing" : "jω-Axis Crossing"
        }</b><br>Real: %{x:.4f}<br>Imag: %{y:.4f}j<br>Critical Gain K: %{customdata:.4g}<extra></extra>`,
      });
    }

    const layout = {
      paper_bgcolor: "transparent",
      plot_bgcolor: "transparent",
      autosize: true,
      margin: { l: 55, r: 25, t: 40, b: 55 },
      font: {
        family: "sans-serif",
        color: textColor,
        size: 11,
      },
      hoverlabel: {
        bgcolor: isDark ? "#18181b" : "#ffffff",
        bordercolor: isDark ? "#3f3f46" : "#e4e4e7",
        font: {
          color: isDark ? "#f4f4f5" : "#18181b",
          family: "sans-serif",
          size: 11,
        },
      },
      legend: {
        orientation: "h",
        yanchor: "bottom",
        y: 1.02,
        xanchor: "right",
        x: 1,
        font: { size: 10, color: textColor },
      },
      shapes,
      xaxis: {
        title: {
          text: isDiscrete ? "Real Part (Re(z))" : "Real Part (σ)",
          font: { size: 12 },
          standoff: 10,
        },
        range: xRange,
        gridcolor: gridColor,
        zerolinecolor: zeroLineColor,
        zerolinewidth: 1.5,
        tickfont: { size: 10, color: textColor },
        scaleanchor: "y",
        scaleratio: 1,
      },
      yaxis: {
        title: {
          text: isDiscrete ? "Imaginary Part (Im(z))" : "Imaginary Part (jω)",
          font: { size: 12 },
        },
        range: yRange,
        gridcolor: gridColor,
        zerolinecolor: zeroLineColor,
        zerolinewidth: 1.5,
        tickfont: { size: 10, color: textColor },
      },
      hovermode: "closest",
    };

    const config = {
      responsive: true,
      displayModeBar: true,
      displaylogo: false,
      modeBarButtonsToRemove: ["lasso2d", "select2d", "toggleSpikelines"],
    };

    Plotly.react(containerRef.current, traces, layout, config);

    const handleResize = () => {
      if (containerRef.current) {
        Plotly.Plots.resize(containerRef.current);
      }
    };

    window.addEventListener("resize", handleResize);
    return () => {
      window.removeEventListener("resize", handleResize);
      if (containerRef.current) {
        Plotly.purge(containerRef.current);
      }
    };
  }, [plotData, resolvedTheme, getAccentHex]);

  return (
    <div className="w-full h-[460px] min-h-[400px] flex items-center justify-center">
      {!plotData ? (
        <div className="text-center text-muted-foreground text-xs space-y-1">
          <p className="font-semibold">No root locus data available</p>
          <p>Enter system parameters and click Calculate Root Locus to view branches.</p>
        </div>
      ) : (
        <div ref={containerRef} className="w-full h-full" />
      )}
    </div>
  );
};

