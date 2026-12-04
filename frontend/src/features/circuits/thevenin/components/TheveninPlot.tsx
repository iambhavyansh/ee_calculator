import React, { useEffect, useRef } from "react";
// @ts-expect-error - plotly.js-basic-dist-min does not export default typed module
import Plotly from "plotly.js-basic-dist-min";
import { TheveninCharacteristicPlotData } from "@/api/types";
import { useTheme } from "@/context/ThemeContext";

interface TheveninPlotProps {
  plotData: TheveninCharacteristicPlotData | null;
}

export const TheveninPlot: React.FC<TheveninPlotProps> = ({ plotData }) => {
  const containerRef = useRef<HTMLDivElement>(null);
  const { resolvedTheme, getAccentHex } = useTheme();

  useEffect(() => {
    const el = containerRef.current;
    if (!el) return;

    if (!plotData || plotData.rl_values.length === 0) {
      Plotly.purge(el);
      return;
    }

    const isDark = resolvedTheme === "dark";
    const accentHex = getAccentHex();
    const textColor = isDark ? "#e4e4e7" : "#18181b";
    const gridColor = isDark ? "rgba(255,255,255,0.10)" : "rgba(0,0,0,0.08)";
    const voltageColor = isDark ? "#38bdf8" : "#0284c7";
    const peakColor = isDark ? "#fb923c" : "#ea580c";
    const operatingColor = isDark ? "#4ade80" : "#16a34a";

    const traces: Record<string, unknown>[] = [
      {
        x: plotData.rl_values,
        y: plotData.power_w,
        type: "scatter",
        mode: "lines",
        name: "Load Power P_L (W)",
        line: { color: accentHex, width: 2.5 },
        hovertemplate: "R_L: %{x:.4g} Ω<br>P_L: %{y:.4g} W<extra></extra>",
      },
      {
        x: plotData.rl_values,
        y: plotData.voltage_mag_v,
        type: "scatter",
        mode: "lines",
        yaxis: "y2",
        name: plotData.is_ac ? "|V_L| RMS (V)" : "|V_L| (V)",
        line: { color: voltageColor, width: 2, dash: "dot" },
        hovertemplate: "R_L: %{x:.4g} Ω<br>|V_L|: %{y:.4g} V<extra></extra>",
      },
      {
        x: [plotData.peak_rl_ohm],
        y: [plotData.peak_power_w],
        type: "scatter",
        mode: "markers",
        name: `Peak Resistive (R_L = ${plotData.peak_rl_ohm.toPrecision(3)} Ω)`,
        marker: { color: peakColor, size: 10, symbol: "diamond" },
        hovertemplate:
          "<b>Peak Resistive Power</b><br>R_L = %{x:.4g} Ω<br>P_L = %{y:.4g} W<extra></extra>",
      },
    ];

    if (
      plotData.operating_rl_ohm !== null &&
      plotData.operating_power_w !== null
    ) {
      traces.push({
        x: [plotData.operating_rl_ohm],
        y: [plotData.operating_power_w],
        type: "scatter",
        mode: "markers",
        name: `Connected Load (R_L = ${plotData.operating_rl_ohm.toPrecision(3)} Ω)`,
        marker: { color: operatingColor, size: 11, symbol: "circle" },
        hovertemplate:
          "<b>Operating Point</b><br>R_L = %{x:.4g} Ω<br>P_L = %{y:.4g} W<extra></extra>",
      });
    }

    const layout = {
      autosize: true,
      height: 360,
      margin: { t: 28, r: 64, b: 52, l: 64 },
      paper_bgcolor: "transparent",
      plot_bgcolor: "transparent",
      font: { color: textColor, size: 12 },
      xaxis: {
        title: { text: "Load Resistance R_L (Ω)" },
        gridcolor: gridColor,
        zeroline: false,
      },
      yaxis: {
        title: { text: "Active Power P_L (W)" },
        gridcolor: gridColor,
        zerolinecolor: gridColor,
      },
      yaxis2: {
        title: { text: plotData.is_ac ? "Terminal Voltage |V_L| (V RMS)" : "Terminal Voltage |V_L| (V)" },
        overlaying: "y",
        side: "right",
        showgrid: false,
      },
      legend: {
        orientation: "h",
        yanchor: "bottom",
        y: 1.02,
        xanchor: "left",
        x: 0,
      },
    };

    Plotly.newPlot(el, traces, layout, { responsive: true, displayModeBar: false });

    return () => {
      Plotly.purge(el);
    };
  }, [plotData, resolvedTheme, getAccentHex]);

  if (!plotData || plotData.rl_values.length === 0) {
    return (
      <div className="h-[200px] flex items-center justify-center text-sm text-muted-foreground border rounded-md bg-muted/10 px-4 text-center">
        Load sweep plot is available when the equivalent resistance R_th is finite and strictly positive.
      </div>
    );
  }

  return <div ref={containerRef} className="w-full min-h-[360px]" />;
};
