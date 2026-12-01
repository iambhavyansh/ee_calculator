import React, { useEffect, useRef } from "react";
// @ts-expect-error - plotly.js-basic-dist-min does not export default typed module
import Plotly from "plotly.js-basic-dist-min";
import { BodePlotData, BodeResults } from "@/api/types";
import { useTheme } from "@/context/ThemeContext";

interface BodePlotProps {
  plotData: BodePlotData | null;
  results?: BodeResults | null;
}

export const BodePlot: React.FC<BodePlotProps> = ({ plotData, results }) => {
  const containerRef = useRef<HTMLDivElement>(null);
  const { resolvedTheme, getAccentHex } = useTheme();

  useEffect(() => {
    if (!containerRef.current) return;

    if (!plotData || !plotData.frequency || plotData.frequency.length === 0) {
      Plotly.purge(containerRef.current);
      return;
    }

    const isDark = resolvedTheme === "dark";
    const accentHex = getAccentHex();
    const textColor = isDark ? "#e5e7eb" : "#1f2937";
    const gridColor = isDark ? "rgba(255, 255, 255, 0.12)" : "rgba(0, 0, 0, 0.1)";
    const zeroLineColor = isDark ? "rgba(255, 255, 255, 0.3)" : "rgba(0, 0, 0, 0.35)";

    const { frequency, magnitude_db, phase_deg } = plotData;

    // Filter valid numerical entries
    const validPoints: { w: number; mag: number; phase: number }[] = [];
    frequency.forEach((w, i) => {
      const m = magnitude_db[i];
      const p = phase_deg[i];
      if (w !== null && m !== null && p !== null && w > 0) {
        validPoints.push({ w, mag: m, phase: p });
      }
    });

    if (validPoints.length === 0) {
      Plotly.purge(containerRef.current);
      return;
    }

    const xVals = validPoints.map((pt) => pt.w);
    const magVals = validPoints.map((pt) => pt.mag);
    const phaseVals = validPoints.map((pt) => pt.phase);

    // 1. Magnitude Trace (Top Subplot: yaxis)
    const traceMag = {
      x: xVals,
      y: magVals,
      type: "scatter",
      mode: "lines",
      name: "Magnitude (dB)",
      line: {
        color: accentHex,
        width: 2.2,
      },
      xaxis: "x",
      yaxis: "y",
      hovertemplate: "<b>Magnitude</b>: %{y:.2f} dB<br>Freq: %{x:.4f} rad/s<extra></extra>",
    };

    // 2. Phase Trace (Bottom Subplot: yaxis2)
    const tracePhase = {
      x: xVals,
      y: phaseVals,
      type: "scatter",
      mode: "lines",
      name: "Phase (°)",
      line: {
        color: "#06b6d4", // Cyan
        width: 2.2,
      },
      xaxis: "x",
      yaxis: "y2",
      hovertemplate: "<b>Phase</b>: %{y:.2f}°<br>Freq: %{x:.4f} rad/s<extra></extra>",
    };

    // 3. Margin Marker Traces
    const extraTraces: any[] = [];
    const shapes: any[] = [
      // 0 dB reference line on Magnitude
      {
        type: "line",
        xref: "paper",
        x0: 0,
        x1: 1,
        yref: "y",
        y0: 0,
        y1: 0,
        line: {
          color: isDark ? "rgba(255, 255, 255, 0.35)" : "rgba(0, 0, 0, 0.35)",
          width: 1.5,
          dash: "dot",
        },
      },
      // -180 deg reference line on Phase
      {
        type: "line",
        xref: "paper",
        x0: 0,
        x1: 1,
        yref: "y2",
        y0: -180,
        y1: -180,
        line: {
          color: isDark ? "rgba(255, 255, 255, 0.35)" : "rgba(0, 0, 0, 0.35)",
          width: 1.5,
          dash: "dot",
        },
      },
    ];

    // Gain Crossover Frequency (w_gc) marker on Magnitude (y=0) and vertical guide line
    if (results?.phase_margin_freq && results.phase_margin_freq > 0) {
      const w_gc = results.phase_margin_freq;

      // Vertical guide line across both plots
      shapes.push({
        type: "line",
        xref: "x",
        x0: w_gc,
        x1: w_gc,
        yref: "paper",
        y0: 0,
        y1: 1,
        line: {
          color: "#10b981",
          width: 1.5,
          dash: "dash",
        },
      });

      // Marker on Magnitude at 0 dB
      extraTraces.push({
        x: [w_gc],
        y: [0],
        type: "scatter",
        mode: "markers+text",
        name: "Gain Crossover (ω_gc)",
        marker: {
          color: "#10b981",
          size: 10,
          symbol: "circle",
          line: { color: isDark ? "#ffffff" : "#064e3b", width: 2 },
        },
        text: [`ω_gc = ${w_gc.toFixed(2)}`],
        textposition: "top right",
        textfont: { size: 10, color: isDark ? "#34d399" : "#047857", family: "sans-serif" },
        xaxis: "x",
        yaxis: "y",
        hovertemplate: `<b>Gain Crossover (ω_gc)</b><br>Freq: ${w_gc.toFixed(4)} rad/s<br>Gain: 0.00 dB<extra></extra>`,
      });
    }

    // Phase Crossover Frequency (w_pc) marker on Phase (y=-180) and vertical guide line
    if (results?.gain_margin_freq && results.gain_margin_freq > 0) {
      const w_pc = results.gain_margin_freq;

      // Vertical guide line across both plots
      shapes.push({
        type: "line",
        xref: "x",
        x0: w_pc,
        x1: w_pc,
        yref: "paper",
        y0: 0,
        y1: 1,
        line: {
          color: "#f59e0b",
          width: 1.5,
          dash: "dash",
        },
      });

      // Marker on Phase at -180 deg
      extraTraces.push({
        x: [w_pc],
        y: [-180],
        type: "scatter",
        mode: "markers+text",
        name: "Phase Crossover (ω_pc)",
        marker: {
          color: "#f59e0b",
          size: 10,
          symbol: "diamond",
          line: { color: isDark ? "#ffffff" : "#78350f", width: 2 },
        },
        text: [`ω_pc = ${w_pc.toFixed(2)}`],
        textposition: "bottom right",
        textfont: { size: 10, color: isDark ? "#fbbf24" : "#b45309", family: "sans-serif" },
        xaxis: "x",
        yaxis: "y2",
        hovertemplate: `<b>Phase Crossover (ω_pc)</b><br>Freq: ${w_pc.toFixed(4)} rad/s<br>Phase: -180.00°<extra></extra>`,
      });
    }

    const layout = {
      paper_bgcolor: "transparent",
      plot_bgcolor: "transparent",
      autosize: true,
      margin: { l: 55, r: 25, t: 30, b: 50 },
      grid: { rows: 2, columns: 1, pattern: "coupled", roworder: "top to bottom" },
      font: { family: "sans-serif", color: textColor, size: 10 },
      showlegend: true,
      legend: {
        orientation: "h",
        yanchor: "bottom",
        y: 1.02,
        xanchor: "right",
        x: 1,
        font: { size: 10, color: textColor },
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
      shapes,
      xaxis: {
        type: "log",
        title: { text: "Frequency (rad/s)", font: { size: 11 }, standoff: 5 },
        gridcolor: gridColor,
        tickfont: { size: 10, color: textColor },
        showspikes: true,
        spikethickness: 1,
        spikedash: "dot",
        spikemode: "across",
        spikecolor: isDark ? "rgba(255,255,255,0.25)" : "rgba(0,0,0,0.25)",
      },
      yaxis: {
        title: { text: "Magnitude (dB)", font: { size: 11 } },
        gridcolor: gridColor,
        zerolinecolor: zeroLineColor,
        zerolinewidth: 1.5,
        tickfont: { size: 10, color: textColor },
        domain: [0.55, 1.0],
      },
      yaxis2: {
        title: { text: "Phase (deg)", font: { size: 11 } },
        gridcolor: gridColor,
        zerolinecolor: zeroLineColor,
        zerolinewidth: 1.5,
        tickfont: { size: 10, color: textColor },
        domain: [0.0, 0.45],
      },
      hovermode: "closest",
    };

    const config = {
      responsive: true,
      displayModeBar: true,
      displaylogo: false,
      modeBarButtonsToRemove: ["lasso2d", "select2d"],
    };

    Plotly.react(containerRef.current, [traceMag, tracePhase, ...extraTraces], layout, config);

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
  }, [plotData, results, resolvedTheme, getAccentHex]);

  return (
    <div className="w-full h-[450px] min-h-[400px] flex items-center justify-center">
      {!plotData ? (
        <div className="text-center text-muted-foreground text-xs space-y-1">
          <p className="font-semibold">No Bode plot data available</p>
          <p>Enter system parameters and click Calculate to view the frequency response.</p>
        </div>
      ) : (
        <div ref={containerRef} className="w-full h-full" />
      )}
    </div>
  );
};
