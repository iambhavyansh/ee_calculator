import React, { useEffect, useRef } from "react";
// @ts-expect-error - plotly.js-basic-dist-min does not export default typed module
import Plotly from "plotly.js-basic-dist-min";
import { SamplingComparisonPlotData } from "@/api/types";
import { useTheme } from "@/context/ThemeContext";

interface SamplingPlotProps {
  plotData: SamplingComparisonPlotData | null;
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

export const SamplingPlot: React.FC<SamplingPlotProps> = ({ plotData }) => {
  const containerRef = useRef<HTMLDivElement>(null);
  const { resolvedTheme, getAccentHex } = useTheme();

  useEffect(() => {
    const el = containerRef.current;
    if (!el) return;

    if (!plotData || plotData.t_continuous.length === 0) {
      Plotly.purge(el);
      return;
    }

    const isDark = resolvedTheme === "dark";
    const accentHex = getAccentHex();
    const textColor = isDark ? "#e4e4e7" : "#18181b";
    const gridColor = isDark ? "rgba(255,255,255,0.10)" : "rgba(0,0,0,0.08)";
    const zeroLineColor = isDark ? "rgba(255,255,255,0.32)" : "rgba(0,0,0,0.32)";
    const sampleColor = isDark ? "#fb923c" : "#ea580c";

    const { sx, sy } = buildStemSegments(plotData.t_sampled, plotData.sampled_values);

    const traces = [
      {
        x: plotData.t_continuous,
        y: plotData.continuous_values,
        type: "scatter",
        mode: "lines",
        name: "Original Continuous x(t)",
        line: { color: accentHex, width: 2 },
        hovertemplate: "<b>x(t)</b><br>t: %{x:.5g} s<br>value: %{y:.4g}<extra></extra>",
      },
      {
        x: sx,
        y: sy,
        type: "scatter",
        mode: "lines",
        showlegend: false,
        hoverinfo: "skip",
        line: { color: sampleColor, width: 1.4 },
      },
      {
        x: plotData.t_sampled,
        y: plotData.sampled_values,
        type: "scatter",
        mode: "markers",
        name: `Sampled x(nT_s) @ ${plotData.sampling_rate_hz} Hz`,
        marker: { color: sampleColor, size: 7.5 },
        hovertemplate: "<b>Sample</b><br>t: %{x:.5g} s<br>x[n]: %{y:.4g}<extra></extra>",
      },
    ];

    Plotly.react(
      el,
      traces,
      {
        autosize: true,
        height: 380,
        margin: { t: 36, r: 24, b: 50, l: 60 },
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
        xaxis: {
          title: { text: "Time t (s)", font: { size: 12, color: textColor } },
          gridcolor: gridColor,
          zerolinecolor: zeroLineColor,
          tickfont: { color: textColor, size: 11 },
        },
        yaxis: {
          title: { text: "Amplitude", font: { size: 12, color: textColor } },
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

  if (!plotData || plotData.t_continuous.length === 0) {
    return (
      <div className="flex items-center justify-center h-[300px] text-sm text-muted-foreground">
        Configure the input signal and sampling rate, then click Check Sampling Rate.
      </div>
    );
  }

  return <div ref={containerRef} className="w-full" />;
};
