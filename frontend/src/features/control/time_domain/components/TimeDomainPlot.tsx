import React, { useEffect, useRef } from "react";
// @ts-expect-error - plotly.js-basic-dist-min does not export default typed module
import Plotly from "plotly.js-basic-dist-min";
import { TimeDomainPlotData, TimeDomainResults } from "@/api/types";
import { useTheme } from "@/context/ThemeContext";

interface TimeDomainPlotProps {
  plotData: TimeDomainPlotData | null;
  results?: TimeDomainResults | null;
}

export const TimeDomainPlot: React.FC<TimeDomainPlotProps> = ({ plotData, results }) => {
  const containerRef = useRef<HTMLDivElement>(null);
  const { resolvedTheme, getAccentHex } = useTheme();

  useEffect(() => {
    if (!containerRef.current) return;

    if (!plotData || !plotData.time || plotData.time.length === 0) {
      Plotly.purge(containerRef.current);
      return;
    }

    const isDark = resolvedTheme === "dark";
    const accentHex = getAccentHex();
    const textColor = isDark ? "#e5e7eb" : "#1f2937";
    const gridColor = isDark ? "rgba(255, 255, 255, 0.12)" : "rgba(0, 0, 0, 0.1)";
    const zeroLineColor = isDark ? "rgba(255, 255, 255, 0.35)" : "rgba(0, 0, 0, 0.4)";

    const { domain, time, response, input } = plotData;
    const isDiscrete = domain === "discrete";

    // Filter valid response points
    const validT: number[] = [];
    const validY: number[] = [];
    time.forEach((t, i) => {
      const y = response[i];
      if (y !== null && y !== undefined) {
        validT.push(t);
        validY.push(y);
      }
    });

    const traces: any[] = [];
    const shapes: any[] = [];

    // Reference input u(t) if available
    const validUT: number[] = [];
    const validUY: number[] = [];
    time.forEach((t, i) => {
      const u = input[i];
      if (u !== null && u !== undefined) {
        validUT.push(t);
        validUY.push(u);
      }
    });

    if (validUT.length > 0) {
      traces.push({
        x: validUT,
        y: validUY,
        type: "scatter",
        mode: isDiscrete ? "lines+markers" : "lines",
        name: isDiscrete ? "Input u[k]" : "Input u(t)",
        line: {
          color: isDark ? "rgba(161, 161, 170, 0.65)" : "rgba(113, 113, 122, 0.65)",
          width: 1.5,
          dash: "dash",
          shape: isDiscrete ? "hv" : "linear",
        },
        ...(isDiscrete ? { marker: { size: 4 } } : {}),
        hovertemplate: `<b>Input</b><br>${isDiscrete ? "t[k]" : "t"}: %{x:.4f} s<br>u: %{y:.4f}<extra></extra>`,
      });
    }

    // System response y(t)
    traces.push({
      x: validT,
      y: validY,
      type: "scatter",
      mode: isDiscrete ? "lines+markers" : "lines",
      name: isDiscrete ? "Response y[k]" : "Response y(t)",
      line: {
        color: accentHex,
        width: 2.5,
        shape: isDiscrete ? "hv" : "linear",
      },
      ...(isDiscrete
        ? {
            marker: {
              color: accentHex,
              size: 6,
            },
          }
        : {}),
      hovertemplate: `<b>Output</b><br>${isDiscrete ? "t[k]" : "t"}: %{x:.4f} s<br>y: %{y:.4f}<extra></extra>`,
    });

    // Peak and steady-state annotations for step response
    const metrics = results?.metrics;
    if (metrics?.steady_state_value !== null && metrics?.steady_state_value !== undefined) {
      shapes.push({
        type: "line",
        xref: "paper",
        x0: 0,
        x1: 1,
        yref: "y",
        y0: metrics.steady_state_value,
        y1: metrics.steady_state_value,
        line: {
          color: isDark ? "rgba(52, 211, 153, 0.55)" : "rgba(5, 150, 105, 0.55)",
          width: 1.2,
          dash: "dot",
        },
      });
    }

    if (
      results?.input_type === "step" &&
      metrics?.peak_time !== null &&
      metrics?.peak_time !== undefined &&
      metrics?.peak_value !== null &&
      metrics?.peak_value !== undefined
    ) {
      traces.push({
        x: [metrics.peak_time],
        y: [metrics.peak_value],
        type: "scatter",
        mode: "markers",
        name: "Peak",
        marker: {
          color: "#f59e0b",
          size: 9,
          symbol: "diamond",
          line: { color: isDark ? "#ffffff" : "#78350f", width: 1.5 },
        },
        hovertemplate: `<b>Peak</b><br>t_p: ${metrics.peak_time.toFixed(4)} s<br>y_peak: ${metrics.peak_value.toFixed(4)}<extra></extra>`,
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
        title: { text: "Time (s)", font: { size: 12 }, standoff: 10 },
        gridcolor: gridColor,
        zerolinecolor: zeroLineColor,
        zerolinewidth: 1.5,
        tickfont: { size: 10, color: textColor },
      },
      yaxis: {
        title: { text: "Amplitude", font: { size: 12 } },
        gridcolor: gridColor,
        zerolinecolor: zeroLineColor,
        zerolinewidth: 1.5,
        tickfont: { size: 10, color: textColor },
      },
      hovermode: "x unified",
    };

    const config = {
      responsive: true,
      displayModeBar: true,
      displaylogo: false,
      modeBarButtonsToRemove: ["lasso2d", "select2d"],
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
  }, [plotData, results, resolvedTheme, getAccentHex]);

  return (
    <div className="w-full h-[430px] min-h-[380px] flex items-center justify-center">
      {!plotData || plotData.time.length === 0 ? (
        <div className="text-center text-muted-foreground text-xs space-y-1">
          <p className="font-semibold">No time-domain response plotted</p>
          <p>Configure your system and input signal, then click Simulate Response.</p>
        </div>
      ) : (
        <div ref={containerRef} className="w-full h-full" />
      )}
    </div>
  );
};

