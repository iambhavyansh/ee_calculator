import React, { useEffect, useRef } from "react";
// @ts-expect-error - plotly.js-basic-dist-min does not export default typed module
import Plotly from "plotly.js-basic-dist-min";
import { PoleZeroPlotData } from "@/api/types";
import { useTheme } from "@/context/ThemeContext";

interface PoleZeroPlotProps {
  plotData: PoleZeroPlotData | null;
}

export const PoleZeroPlot: React.FC<PoleZeroPlotProps> = ({ plotData }) => {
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

    const { domain, poles, zeros } = plotData;
    const isDiscrete = domain === "discrete";

    // Compute balanced axis bounds
    const allPoints = [...poles, ...zeros];
    const reCoords = allPoints.map((p) => p.re);
    const imCoords = allPoints.map((p) => Math.abs(p.im));

    if (isDiscrete) {
      reCoords.push(-1.2, 1.2);
      imCoords.push(1.2);
    } else {
      reCoords.push(-1.0, 1.0);
      imCoords.push(1.0);
    }

    const minRe = Math.min(...reCoords);
    const maxRe = Math.max(...reCoords);
    const maxIm = Math.max(...imCoords, 1.0);

    const reSpan = Math.max(maxRe - minRe, 2.0);
    const padRe = reSpan * 0.2;
    const padIm = maxIm * 0.25;

    const xRange = [minRe - padRe, maxRe + padRe];
    const yRange = [-(maxIm + padIm), maxIm + padIm];

    // 1. Poles trace (× markers)
    const tracePoles = {
      x: poles.map((p) => p.re),
      y: poles.map((p) => p.im),
      type: "scatter",
      mode: "markers",
      name: `Poles (${poles.length})`,
      marker: {
        color: accentHex,
        size: 11,
        symbol: "x",
        line: {
          color: accentHex,
          width: 2,
        },
      },
      hovertemplate:
        "<b>Pole</b><br>Real: %{x:.4f}<br>Imag: %{y:.4f}j<extra></extra>",
    };

    // 2. Zeros trace (hollow ○ markers)
    const traceZeros = {
      x: zeros.map((z) => z.re),
      y: zeros.map((z) => z.im),
      type: "scatter",
      mode: "markers",
      name: `Zeros (${zeros.length})`,
      marker: {
        color: "rgba(0,0,0,0)",
        size: 12,
        symbol: "circle-open",
        line: {
          color: isDark ? "#22d3ee" : "#0891b2",
          width: 2.5,
        },
      },
      hovertemplate:
        "<b>Zero</b><br>Real: %{x:.4f}<br>Imag: %{y:.4f}j<extra></extra>",
    };

    const traces: any[] = [tracePoles, traceZeros];
    const shapes: any[] = [];

    if (isDiscrete) {
      // Unit circle boundary |z| = 1
      const theta = Array.from({ length: 201 }, (_, i) => (i / 200) * 2 * Math.PI);
      traces.unshift({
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
      // Continuous-time LHP stable shading & jw-axis boundary highlight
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
          color: isDark ? "rgba(52, 211, 153, 0.55)" : "rgba(5, 150, 105, 0.55)",
          width: 1.5,
          dash: "dash",
        },
      });
    }

    const layout = {
      paper_bgcolor: "transparent",
      plot_bgcolor: "transparent",
      autosize: true,
      margin: { l: 55, r: 25, t: 35, b: 55 },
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
    <div className="w-full h-[450px] min-h-[400px] flex items-center justify-center">
      {!plotData ? (
        <div className="text-center text-muted-foreground text-xs space-y-1">
          <p className="font-semibold">No pole-zero data available</p>
          <p>Enter system parameters and click Calculate Pole-Zero to view the map.</p>
        </div>
      ) : (
        <div ref={containerRef} className="w-full h-full" />
      )}
    </div>
  );
};

