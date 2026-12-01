import React, { useEffect, useRef } from "react";
// @ts-expect-error - plotly.js-basic-dist-min does not export default typed module
import Plotly from "plotly.js-basic-dist-min";
import { ConvolutionPlotData } from "@/api/types";
import { useTheme } from "@/context/ThemeContext";

interface ConvolutionPlotProps {
  plotData: ConvolutionPlotData | null;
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

export const ConvolutionPlot: React.FC<ConvolutionPlotProps> = ({ plotData }) => {
  const containerRef = useRef<HTMLDivElement>(null);
  const { resolvedTheme, getAccentHex } = useTheme();

  useEffect(() => {
    const el = containerRef.current;
    if (!el) return;

    if (!plotData || !plotData.y || plotData.y.length === 0) {
      Plotly.purge(el);
      return;
    }

    const isDark = resolvedTheme === "dark";
    const accentHex = getAccentHex();
    const textColor = isDark ? "#e4e4e7" : "#18181b";
    const gridColor = isDark ? "rgba(255,255,255,0.10)" : "rgba(0,0,0,0.08)";
    const zeroLineColor = isDark ? "rgba(255,255,255,0.28)" : "rgba(0,0,0,0.28)";

    const xColor = isDark ? "#38bdf8" : "#0284c7";
    const hColor = isDark ? "#34d399" : "#059669";
    const yColor = accentHex;

    const isDiscrete = plotData.mode === "discrete";
    const traces: Record<string, unknown>[] = [];

    const addSeries = (
      xs: number[],
      ys: number[],
      name: string,
      color: string,
      xaxis: string,
      yaxis: string,
      fillY: boolean
    ) => {
      if (isDiscrete) {
        const { sx, sy } = buildStemSegments(xs, ys);
        traces.push({
          x: sx,
          y: sy,
          xaxis,
          yaxis,
          type: "scatter",
          mode: "lines",
          showlegend: false,
          hoverinfo: "skip",
          line: { color, width: 1.8 },
        });
        traces.push({
          x: xs,
          y: ys,
          xaxis,
          yaxis,
          type: "scatter",
          mode: "markers",
          name,
          marker: { color, size: 7 },
          hovertemplate: `<b>${name}</b><br>n: %{x}<br>value: %{y:.4g}<extra></extra>`,
        });
      } else {
        traces.push({
          x: xs,
          y: ys,
          xaxis,
          yaxis,
          type: "scatter",
          mode: "lines",
          name,
          line: { color, width: fillY ? 2.4 : 2.0 },
          ...(fillY
            ? {
                fill: "tozeroy",
                fillcolor: isDark ? "rgba(59, 130, 246, 0.14)" : "rgba(37, 99, 235, 0.10)",
              }
            : {}),
          hovertemplate: `<b>${name}</b><br>t: %{x:.4f} s<br>value: %{y:.4f}<extra></extra>`,
        });
      }
    };

    addSeries(plotData.x, plotData.x_values, plotData.x_label, xColor, "x3", "y3", false);
    addSeries(plotData.h, plotData.h_values, plotData.h_label, hColor, "x2", "y2", false);
    addSeries(plotData.y, plotData.y_values, plotData.y_label, yColor, "x", "y", true);

    const allCoords = [...plotData.x, ...plotData.h, ...plotData.y];
    const minCoord = Math.min(...allCoords);
    const maxCoord = Math.max(...allCoords);
    const span = Math.max(1, maxCoord - minCoord);
    const pad = isDiscrete ? Math.max(0.6, span * 0.05) : span * 0.02;
    const sharedRange = [minCoord - pad, maxCoord + pad];

    const commonAxisStyle = {
      gridcolor: gridColor,
      zeroline: true,
      zerolinecolor: zeroLineColor,
      zerolinewidth: 1,
      tickfont: { color: textColor, size: 11 },
      linecolor: gridColor,
    };

    const layout = {
      autosize: true,
      height: 580,
      margin: { t: 36, r: 24, b: 52, l: 64 },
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
        y: 1.06,
        x: 0,
        font: { size: 11, color: textColor },
      },
      xaxis3: {
        ...commonAxisStyle,
        anchor: "y3",
        matches: "x",
        range: sharedRange,
        showticklabels: false,
      },
      yaxis3: {
        ...commonAxisStyle,
        domain: [0.71, 1.0],
        title: { text: plotData.x_label, font: { size: 12, color: textColor } },
      },
      xaxis2: {
        ...commonAxisStyle,
        anchor: "y2",
        matches: "x",
        range: sharedRange,
        showticklabels: false,
      },
      yaxis2: {
        ...commonAxisStyle,
        domain: [0.36, 0.65],
        title: { text: plotData.h_label, font: { size: 12, color: textColor } },
      },
      xaxis: {
        ...commonAxisStyle,
        anchor: "y",
        range: sharedRange,
        title: {
          text: isDiscrete ? "Sample Index n" : "Time t (s)",
          font: { size: 12, color: textColor },
        },
        ...(isDiscrete ? { dtick: span <= 30 ? 1 : undefined } : {}),
      },
      yaxis: {
        ...commonAxisStyle,
        domain: [0.0, 0.3],
        title: { text: plotData.y_label, font: { size: 12, color: textColor } },
      },
    };

    Plotly.react(el, traces, layout, {
      responsive: true,
      displaylogo: false,
      modeBarButtonsToRemove: ["lasso2d", "select2d"],
    });

    return () => {
      if (el) Plotly.purge(el);
    };
  }, [plotData, resolvedTheme, getAccentHex]);

  if (!plotData) {
    return (
      <div className="flex items-center justify-center h-[360px] text-sm text-muted-foreground">
        Configure x and h signals and click Calculate Convolution to visualize y = x * h.
      </div>
    );
  }

  return <div ref={containerRef} className="w-full" />;
};

