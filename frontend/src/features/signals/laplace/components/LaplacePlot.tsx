import React, { useEffect, useRef } from "react";
// @ts-expect-error - plotly.js-basic-dist-min does not export default typed module
import Plotly from "plotly.js-basic-dist-min";
import { LaplaceWaveformPlotData } from "@/api/types";
import { useTheme } from "@/context/ThemeContext";

interface LaplacePlotProps {
  plotData: LaplaceWaveformPlotData | null;
}

export const LaplacePlot: React.FC<LaplacePlotProps> = ({ plotData }) => {
  const containerRef = useRef<HTMLDivElement>(null);
  const { resolvedTheme, getAccentHex } = useTheme();

  useEffect(() => {
    const el = containerRef.current;
    if (!el) return;

    if (!plotData || plotData.t.length === 0) {
      Plotly.purge(el);
      return;
    }

    const isDark = resolvedTheme === "dark";
    const accentHex = getAccentHex();
    const textColor = isDark ? "#e4e4e7" : "#18181b";
    const gridColor = isDark ? "rgba(255,255,255,0.10)" : "rgba(0,0,0,0.08)";
    const zeroLineColor = isDark ? "rgba(255,255,255,0.30)" : "rgba(0,0,0,0.30)";

    const traces = [
      {
        x: plotData.t,
        y: plotData.values,
        type: "scatter",
        mode: "lines",
        name: "x(t)",
        line: { color: accentHex, width: 2.3 },
        hovertemplate: "<b>x(t)</b><br>t: %{x:.4f} s<br>x(t): %{y:.4g}<extra></extra>",
      },
    ];

    Plotly.react(
      el,
      traces,
      {
        autosize: true,
        height: 340,
        margin: { t: 28, r: 24, b: 50, l: 60 },
        paper_bgcolor: "transparent",
        plot_bgcolor: "transparent",
        font: { color: textColor, family: "Inter, system-ui, sans-serif" },
        hovermode: "closest",
        hoverlabel: {
          bgcolor: isDark ? "#18181b" : "#ffffff",
          bordercolor: isDark ? "#3f3f46" : "#d4d4d8",
          font: { color: isDark ? "#f4f4f5" : "#18181b", size: 12 },
        },
        xaxis: {
          title: { text: "Time t (s)", font: { size: 12, color: textColor } },
          gridcolor: gridColor,
          zerolinecolor: zeroLineColor,
          tickfont: { color: textColor, size: 11 },
        },
        yaxis: {
          title: { text: "x(t)", font: { size: 12, color: textColor } },
          gridcolor: gridColor,
          zerolinecolor: zeroLineColor,
          tickfont: { color: textColor, size: 11 },
        },
      },
      { responsive: true, displaylogo: false }
    );

    return () => {
      if (el) Plotly.purge(el);
    };
  }, [plotData, resolvedTheme, getAccentHex]);

  if (!plotData || plotData.t.length === 0) {
    return (
      <div className="flex items-center justify-center h-[280px] text-sm text-muted-foreground">
        Configure x(t) or X(s) and click Calculate Laplace Transform to view results.
      </div>
    );
  }

  return <div ref={containerRef} className="w-full" />;
};

