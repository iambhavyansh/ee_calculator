import React, { useEffect, useRef } from "react";
// @ts-expect-error - plotly.js-basic-dist-min does not export default typed module
import Plotly from "plotly.js-basic-dist-min";
import {
  FourierReconstructionPlotData,
  FourierSpectrumPlotData,
} from "@/api/types";
import { useTheme } from "@/context/ThemeContext";

interface FourierPlotProps {
  reconstruction: FourierReconstructionPlotData | null;
  spectrum: FourierSpectrumPlotData | null;
  activeTab: "reconstruction" | "spectrum";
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

export const FourierPlot: React.FC<FourierPlotProps> = ({
  reconstruction,
  spectrum,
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
    const zeroLineColor = isDark ? "rgba(255,255,255,0.30)" : "rgba(0,0,0,0.30)";

    const baseLayout = {
      autosize: true,
      height: 400,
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
    };

    if (activeTab === "reconstruction") {
      if (!reconstruction || reconstruction.t.length === 0) {
        Plotly.purge(el);
        return;
      }

      const traces = [
        {
          x: reconstruction.t,
          y: reconstruction.original,
          type: "scatter",
          mode: "lines",
          name: "Original x(t)",
          line: {
            color: isDark ? "rgba(161,161,170,0.8)" : "rgba(100,116,139,0.8)",
            width: 1.8,
            dash: "dash",
          },
          hovertemplate: "<b>Original</b><br>t: %{x:.4f} s<br>x(t): %{y:.4f}<extra></extra>",
        },
        {
          x: reconstruction.t,
          y: reconstruction.reconstructed,
          type: "scatter",
          mode: "lines",
          name: `Fourier Sum (N=${reconstruction.num_harmonics})`,
          line: { color: accentHex, width: 2.3 },
          hovertemplate: `<b>Partial Sum</b><br>t: %{x:.4f} s<br>x_N(t): %{y:.4f}<extra></extra>`,
        },
      ];

      Plotly.react(
        el,
        traces,
        {
          ...baseLayout,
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
    } else {
      if (!spectrum || spectrum.n.length === 0) {
        Plotly.purge(el);
        return;
      }

      const { sx, sy } = buildStemSegments(spectrum.n, spectrum.magnitude);
      const customData = spectrum.n.map((_, i) => [
        spectrum.freq_hz[i],
        spectrum.an[i],
        spectrum.bn[i],
        spectrum.phase_deg[i],
      ]);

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
          x: spectrum.n,
          y: spectrum.magnitude,
          type: "scatter",
          mode: "markers",
          name: "Harmonic Magnitude |c_n|",
          marker: { color: accentHex, size: 8 },
          customdata: customData,
          hovertemplate:
            "<b>Harmonic n = %{x}</b><br>" +
            "f: %{customdata[0]:.4g} Hz<br>" +
            "|c_n|: %{y:.4g}<br>" +
            "a_n: %{customdata[1]:.4g}, b_n: %{customdata[2]:.4g}<br>" +
            "Phase: %{customdata[3]:.2f}°<extra></extra>",
        },
      ];

      Plotly.react(
        el,
        traces,
        {
          ...baseLayout,
          xaxis: {
            title: { text: "Harmonic Order n", font: { size: 12, color: textColor } },
            gridcolor: gridColor,
            zerolinecolor: zeroLineColor,
            tickfont: { color: textColor, size: 11 },
            ...(spectrum.n.length <= 25 ? { dtick: 1 } : {}),
          },
          yaxis: {
            title: { text: "Magnitude |c_n|", font: { size: 12, color: textColor } },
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
  }, [reconstruction, spectrum, activeTab, resolvedTheme, getAccentHex]);

  const hasData =
    activeTab === "reconstruction"
      ? Boolean(reconstruction && reconstruction.t.length > 0)
      : Boolean(spectrum && spectrum.n.length > 0);

  if (!hasData) {
    return (
      <div className="flex items-center justify-center h-[320px] text-sm text-muted-foreground">
        Configure a periodic waveform and click Calculate Fourier Series.
      </div>
    );
  }

  return <div ref={containerRef} className="w-full" />;
};

