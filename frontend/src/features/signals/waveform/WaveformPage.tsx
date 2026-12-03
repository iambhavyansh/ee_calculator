import React from "react";
import { Activity, Play, RefreshCw, RotateCcw } from "lucide-react";
import { WaveformType } from "@/api/types";
import { ErrorBanner } from "@/components/feedback/ErrorBanner";
import { WarningBanner } from "@/components/feedback/WarningBanner";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { WaveformPlot } from "./components/WaveformPlot";
import { WaveformResultsTable } from "./components/WaveformResultsTable";
import { useWaveformCalculation } from "./hooks/useWaveformCalculation";

const WAVEFORM_GROUPS: {
  group: string;
  items: { id: WaveformType; label: string }[];
}[] = [
  {
    group: "Basic Periodic",
    items: [
      { id: "sine", label: "Sine Wave" },
      { id: "square", label: "Square Wave" },
      { id: "triangle", label: "Triangle Wave" },
      { id: "sawtooth", label: "Sawtooth Wave" },
    ],
  },
  {
    group: "Pulse & Test Signals",
    items: [
      { id: "single_pulse", label: "Single Rectangular Pulse" },
      { id: "pulse_train", label: "Pulse Train" },
      { id: "step", label: "Unit / Scaled Step" },
      { id: "ramp", label: "Linear Ramp" },
      { id: "impulse", label: "Impulse (Dirac Approx.)" },
    ],
  },
  {
    group: "Rectified AC",
    items: [
      { id: "half_wave", label: "Half-Wave Rectified" },
      { id: "full_wave", label: "Full-Wave Rectified" },
    ],
  },
  {
    group: "Three-Phase AC",
    items: [{ id: "three_phase", label: "Three-Phase Balanced" }],
  },
];

const PERIODIC_SET = new Set<WaveformType>([
  "sine",
  "square",
  "triangle",
  "sawtooth",
  "pulse_train",
  "half_wave",
  "full_wave",
  "three_phase",
]);

export const WaveformPage: React.FC = () => {
  const {
    draft,
    setDraft,
    loading,
    results,
    plotData,
    tables,
    warnings,
    generalError,
    handleCalculate,
    handleReset,
  } = useWaveformCalculation();

  const isPeriodic = PERIODIC_SET.has(draft.waveformType);

  return (
    <div className="container max-w-7xl py-6 space-y-6">
      <div className="space-y-1">
        <div className="flex items-center gap-2.5 flex-wrap">
          <Activity className="h-5 w-5 text-primary" />
          <h1 className="text-2xl font-bold tracking-tight">EE Waveform Generator</h1>
          <Badge variant="secondary">Sync</Badge>
        </div>
        <p className="text-sm text-muted-foreground">
          Generate standard periodic, pulse/test, rectified, and balanced three-phase waveforms with
          RMS, mean, peak-to-peak, and crest factor measurements.
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        <Card className="lg:col-span-4">
          <CardHeader className="pb-4">
            <CardTitle className="text-base">Waveform Parameters</CardTitle>
            <CardDescription className="text-xs">
              Select waveform family and configure signal & horizon settings.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div>
              <label className="block text-[11px] text-muted-foreground mb-1">
                Waveform Type
              </label>
              <select
                value={draft.waveformType}
                onChange={(e) =>
                  setDraft((prev) => ({
                    ...prev,
                    waveformType: e.target.value as WaveformType,
                  }))
                }
                className="w-full h-9 rounded-md border border-input bg-background px-2.5 text-xs"
              >
                {WAVEFORM_GROUPS.map((grp) => (
                  <optgroup key={grp.group} label={grp.group}>
                    {grp.items.map((item) => (
                      <option key={item.id} value={item.id}>
                        {item.label}
                      </option>
                    ))}
                  </optgroup>
                ))}
              </select>
            </div>

            <div className="grid grid-cols-2 gap-2.5">
              <div>
                <label className="block text-[11px] text-muted-foreground mb-1">
                  {draft.waveformType === "impulse"
                    ? "Area / Strength"
                    : draft.waveformType === "ramp"
                      ? "Slope"
                      : "Amplitude (Peak)"}
                </label>
                <Input
                  value={draft.amplitude}
                  onChange={(e) =>
                    setDraft((prev) => ({ ...prev, amplitude: e.target.value }))
                  }
                  className="h-8 text-xs font-mono"
                />
              </div>

              <div>
                <label className="block text-[11px] text-muted-foreground mb-1">
                  DC Offset
                </label>
                <Input
                  value={draft.dcOffset}
                  onChange={(e) =>
                    setDraft((prev) => ({ ...prev, dcOffset: e.target.value }))
                  }
                  className="h-8 text-xs font-mono"
                />
              </div>

              {isPeriodic && (
                <>
                  <div>
                    <label className="block text-[11px] text-muted-foreground mb-1">
                      Frequency (Hz)
                    </label>
                    <Input
                      value={draft.frequencyHz}
                      onChange={(e) =>
                        setDraft((prev) => ({ ...prev, frequencyHz: e.target.value }))
                      }
                      className="h-8 text-xs font-mono"
                    />
                  </div>
                  <div>
                    <label className="block text-[11px] text-muted-foreground mb-1">
                      Phase Shift (°)
                    </label>
                    <Input
                      value={draft.phaseDeg}
                      onChange={(e) =>
                        setDraft((prev) => ({ ...prev, phaseDeg: e.target.value }))
                      }
                      className="h-8 text-xs font-mono"
                    />
                  </div>
                </>
              )}

              {(draft.waveformType === "square" || draft.waveformType === "pulse_train") && (
                <div>
                  <label className="block text-[11px] text-muted-foreground mb-1">
                    Duty Cycle (0–1)
                  </label>
                  <Input
                    value={draft.dutyCycle}
                    onChange={(e) =>
                      setDraft((prev) => ({ ...prev, dutyCycle: e.target.value }))
                    }
                    className="h-8 text-xs font-mono"
                  />
                </div>
              )}

              {draft.waveformType === "three_phase" && (
                <div>
                  <label className="block text-[11px] text-muted-foreground mb-1">
                    Phase Sequence
                  </label>
                  <select
                    value={draft.phaseSequence}
                    onChange={(e) =>
                      setDraft((prev) => ({
                        ...prev,
                        phaseSequence: e.target.value as "ABC" | "ACB",
                      }))
                    }
                    className="w-full h-8 rounded-md border border-input bg-background px-2 text-xs font-mono"
                  >
                    <option value="ABC">ABC (Positive)</option>
                    <option value="ACB">ACB (Negative)</option>
                  </select>
                </div>
              )}

              {!isPeriodic && (
                <div>
                  <label className="block text-[11px] text-muted-foreground mb-1">
                    Delay / Onset t₀ (s)
                  </label>
                  <Input
                    value={draft.delayS}
                    onChange={(e) =>
                      setDraft((prev) => ({ ...prev, delayS: e.target.value }))
                    }
                    className="h-8 text-xs font-mono"
                  />
                </div>
              )}

              {draft.waveformType === "single_pulse" && (
                <div>
                  <label className="block text-[11px] text-muted-foreground mb-1">
                    Pulse Width W (s)
                  </label>
                  <Input
                    value={draft.pulseWidthS}
                    onChange={(e) =>
                      setDraft((prev) => ({ ...prev, pulseWidthS: e.target.value }))
                    }
                    className="h-8 text-xs font-mono"
                  />
                </div>
              )}
            </div>

            <div className="grid grid-cols-3 gap-2">
              <div>
                <label className="block text-[11px] text-muted-foreground mb-1">
                  t_start (s)
                </label>
                <Input
                  value={draft.tStart}
                  onChange={(e) => setDraft((prev) => ({ ...prev, tStart: e.target.value }))}
                  className="h-8 text-xs font-mono"
                />
              </div>
              <div>
                <label className="block text-[11px] text-muted-foreground mb-1">
                  t_end (auto)
                </label>
                <Input
                  value={draft.tEnd}
                  onChange={(e) => setDraft((prev) => ({ ...prev, tEnd: e.target.value }))}
                  placeholder="auto"
                  className="h-8 text-xs font-mono"
                />
              </div>
              <div>
                <label className="block text-[11px] text-muted-foreground mb-1">
                  Points
                </label>
                <Input
                  value={draft.numPoints}
                  onChange={(e) =>
                    setDraft((prev) => ({ ...prev, numPoints: e.target.value }))
                  }
                  className="h-8 text-xs font-mono"
                />
              </div>
            </div>

            <div className="flex gap-2 pt-1">
              <Button
                onClick={() => void handleCalculate()}
                disabled={loading}
                className="flex-1 gap-2"
              >
                {loading ? (
                  <RefreshCw className="h-4 w-4 animate-spin" />
                ) : (
                  <Play className="h-4 w-4" />
                )}
                {loading ? "Generating..." : "Generate Waveform"}
              </Button>
              <Button
                type="button"
                variant="outline"
                onClick={handleReset}
                disabled={loading}
                title="Reset to defaults"
              >
                <RotateCcw className="h-4 w-4" />
              </Button>
            </div>
          </CardContent>
        </Card>

        <div className="lg:col-span-8 space-y-4">
          {generalError && <ErrorBanner message={generalError} />}
          <WarningBanner warnings={warnings} />

          <Card>
            <CardHeader className="pb-2">
              <CardTitle className="text-base">Waveform Plot</CardTitle>
              <CardDescription className="text-xs">
                Interactive time-domain waveform display over [t_start, t_end].
              </CardDescription>
            </CardHeader>
            <CardContent>
              <WaveformPlot plotData={plotData} />
            </CardContent>
          </Card>

          <WaveformResultsTable results={results} tables={tables} />
        </div>
      </div>
    </div>
  );
};
