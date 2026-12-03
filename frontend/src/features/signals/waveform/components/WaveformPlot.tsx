import React, { useEffect, useRef } from "react";
// @ts-expect-error - plotly.js-basic-dist-min does not export default typed module
import Plotly from "plotly.js-basic-dist-min";
import { WaveformPlotData } from "@/api/types";
import { useTheme } from "@/context/ThemeContext";

interface WaveformPlotProps {
  plotData: WaveformPlotData | null;
}

export const WaveformPlot: React.FC<WaveformPlotProps> = ({ plotData }) => {
  const containerRef = useRef<HTMLDivElement>(null);
  const { resolvedTheme, getAccentHex } = useTheme();

  useEffect(() => {
    const el = containerRef.current;
    if (!el) return;

    if (!plotData || plotData.t.length === 0 || plotData.series.length === 0) {
      Plotly.purge(el);
      return;
    }

    const isDark = resolvedTheme === "dark";
    const accentHex = getAccentHex();
    const textColor = isDark ? "#e4e4e7" : "#18181b";
    const gridColor = isDark ? "rgba(255,255,255,0.10)" : "rgba(0,0,0,0.08)";
    const zeroLineColor = isDark ? "rgba(255,255,255,0.32)" : "rgba(0,0,0,0.32)";
    const palette = [accentHex, isDark ? "#34d399" : "#059669", isDark ? "#fb923c" : "#ea580c"];

    const traces = plotData.series.map((s, idx) => ({
      x: plotData.t,
      y: s.values,
      type: "scatter",
      mode: "lines",
      name: s.name,
      line: { color: palette[idx % palette.length], width: 2.1 },
      hovertemplate: `<b>${s.name}</b><br>t: %{x:.5g} s<br>Amplitude: %{y:.4g}<extra></extra>`,
    }));

    Plotly.react(
      el,
      traces,
      {
        autosize: true,
        height: 390,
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

  if (!plotData || plotData.t.length === 0) {
    return (
      <div className="flex items-center justify-center h-[300px] text-sm text-muted-foreground">
        Select a waveform family and click Generate Waveform.
      </div>
    );
  }

  return <div ref={containerRef} className="w-full" />;
};
