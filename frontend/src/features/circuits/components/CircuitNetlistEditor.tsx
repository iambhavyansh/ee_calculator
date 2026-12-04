import React from "react";
import { Plus, Trash2 } from "lucide-react";
import {
  CircuitElement,
  CircuitElementType,
  CircuitMode,
  CircuitNetlist,
} from "@/api/types";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";

export interface CircuitElementDraft {
  id: string;
  type: CircuitElementType;
  nodeP: string;
  nodeN: string;
  value: string;
  phaseDeg: string;
  impRe: string;
  impIm: string;
  ctrlP: string;
  ctrlN: string;
  ctrlElementId: string;
  gain: string;
}

export interface CircuitNetlistDraft {
  mode: CircuitMode;
  frequencyHz: string;
  elements: CircuitElementDraft[];
}

export const ELEMENT_TYPE_LABELS: Record<CircuitElementType, string> = {
  resistor: "Resistor (R)",
  capacitor: "Capacitor (C)",
  inductor: "Inductor (L)",
  impedance: "Impedance (Z)",
  voltage_source: "Voltage Source (V)",
  current_source: "Current Source (I)",
  vcvs: "VCVS (E)",
  vccs: "VCCS (G)",
  ccvs: "CCVS (H)",
  cccs: "CCCS (F)",
};

export function createEmptyElementDraft(index: number): CircuitElementDraft {
  return {
    id: `R${index}`,
    type: "resistor",
    nodeP: "a",
    nodeN: "0",
    value: "10",
    phaseDeg: "0",
    impRe: "10",
    impIm: "0",
    ctrlP: "a",
    ctrlN: "0",
    ctrlElementId: "",
    gain: "1",
  };
}

export function netlistToDraft(netlist: CircuitNetlist): CircuitNetlistDraft {
  return {
    mode: netlist.mode,
    frequencyHz: netlist.frequency_hz !== undefined ? String(netlist.frequency_hz) : "60",
    elements: netlist.elements.map((el) => ({
      id: el.id,
      type: el.type,
      nodeP: el.node_p,
      nodeN: el.node_n,
      value: el.value !== undefined ? String(el.value) : "1",
      phaseDeg: el.phase_deg !== undefined ? String(el.phase_deg) : "0",
      impRe: el.impedance ? String(el.impedance.re) : "0",
      impIm: el.impedance ? String(el.impedance.im) : "0",
      ctrlP: el.ctrl_p ?? "a",
      ctrlN: el.ctrl_n ?? "0",
      ctrlElementId: el.ctrl_element_id ?? "",
      gain: el.gain !== undefined ? String(el.gain) : "1",
    })),
  };
}

function parseFinite(raw: string, label: string): number {
  const trimmed = raw.trim();
  if (!trimmed) {
    throw new Error(`${label} is required.`);
  }
  const num = Number(trimmed);
  if (!Number.isFinite(num)) {
    throw new Error(`${label} must be a valid finite number.`);
  }
  return num;
}

export function buildNetlistPayload(draft: CircuitNetlistDraft): CircuitNetlist {
  const freq =
    draft.mode === "ac" ? parseFinite(draft.frequencyHz, "AC Frequency (Hz)") : undefined;

  const elements: CircuitElement[] = draft.elements.map((el, idx) => {
    const id = el.id.trim();
    const nodeP = el.nodeP.trim();
    const nodeN = el.nodeN.trim();
    if (!id) throw new Error(`Element #${idx + 1} must have an ID.`);
    if (!nodeP || !nodeN) throw new Error(`Element '${id}' must specify Node+ and Node-.`);

    const base: CircuitElement = {
      id,
      type: el.type,
      node_p: nodeP,
      node_n: nodeN,
    };

    if (el.type === "resistor" || el.type === "capacitor" || el.type === "inductor") {
      base.value = parseFinite(el.value, `${id} value`);
    } else if (el.type === "impedance") {
      base.impedance = {
        re: parseFinite(el.impRe, `${id} R (Ω)`),
        im: parseFinite(el.impIm, `${id} X (Ω)`),
      };
    } else if (el.type === "voltage_source" || el.type === "current_source") {
      base.value = parseFinite(el.value, `${id} value`);
      if (draft.mode === "ac") {
        base.phase_deg = parseFinite(el.phaseDeg || "0", `${id} phase`);
      }
    } else if (el.type === "vcvs" || el.type === "vccs") {
      const ctrlP = el.ctrlP.trim();
      const ctrlN = el.ctrlN.trim();
      if (!ctrlP || !ctrlN) {
        throw new Error(`Dependent source '${id}' must specify Ctrl+ and Ctrl- nodes.`);
      }
      base.ctrl_p = ctrlP;
      base.ctrl_n = ctrlN;
      base.gain = parseFinite(el.gain, `${id} gain`);
    } else if (el.type === "ccvs" || el.type === "cccs") {
      const ctrlId = el.ctrlElementId.trim();
      if (!ctrlId) {
        throw new Error(`Current-controlled source '${id}' must specify Controlling Element ID.`);
      }
      base.ctrl_element_id = ctrlId;
      base.gain = parseFinite(el.gain, `${id} gain`);
    }

    return base;
  });

  return draft.mode === "ac"
    ? { mode: "ac", frequency_hz: freq, elements }
    : { mode: "dc", elements };
}

interface CircuitNetlistEditorProps {
  draft: CircuitNetlistDraft;
  onChange: React.Dispatch<React.SetStateAction<CircuitNetlistDraft>>;
  disabled?: boolean;
}

export const CircuitNetlistEditor: React.FC<CircuitNetlistEditorProps> = ({
  draft,
  onChange,
  disabled = false,
}) => {
  const isAc = draft.mode === "ac";

  const updateElement = (
    idx: number,
    patch: Partial<CircuitElementDraft>
  ) => {
    onChange((prev) => ({
      ...prev,
      elements: prev.elements.map((item, i) => (i === idx ? { ...item, ...patch } : item)),
    }));
  };

  const addElement = () => {
    onChange((prev) => ({
      ...prev,
      elements: [...prev.elements, createEmptyElementDraft(prev.elements.length + 1)],
    }));
  };

  const removeElement = (idx: number) => {
    onChange((prev) => ({
      ...prev,
      elements: prev.elements.filter((_, i) => i !== idx),
    }));
  };

  return (
    <div className="space-y-4">
      {/* Mode & AC frequency controls */}
      <div className="flex flex-wrap items-end gap-4">
        <div className="space-y-1.5">
          <label className="text-xs font-medium text-muted-foreground">Analysis Mode</label>
          <div className="inline-flex rounded-md border bg-muted/40 p-0.5">
            {(["dc", "ac"] as const).map((m) => (
              <button
                key={m}
                type="button"
                disabled={disabled}
                onClick={() => onChange((prev) => ({ ...prev, mode: m }))}
                className={`px-3 py-1.5 text-xs font-medium rounded-sm transition-colors ${
                  draft.mode === m
                    ? "bg-background text-foreground shadow-sm"
                    : "text-muted-foreground hover:text-foreground"
                }`}
              >
                {m === "dc" ? "DC" : "AC Phasor"}
              </button>
            ))}
          </div>
        </div>

        {isAc && (
          <div className="space-y-1.5 w-44">
            <label htmlFor="ac-freq-hz" className="text-xs font-medium text-muted-foreground">
              Frequency (Hz)
            </label>
            <Input
              id="ac-freq-hz"
              value={draft.frequencyHz}
              disabled={disabled}
              onChange={(e) =>
                onChange((prev) => ({ ...prev, frequencyHz: e.target.value }))
              }
              placeholder="60"
              className="h-8 text-xs font-mono"
            />
          </div>
        )}

        <div className="ml-auto text-xs text-muted-foreground">
          Ground reference: <code className="px-1 py-0.5 rounded bg-muted">0</code> (or{" "}
          <code className="px-1 py-0.5 rounded bg-muted">gnd</code>)
        </div>
      </div>

      {/* Element rows */}
      <div className="space-y-2">
        {draft.elements.map((el, idx) => {
          const unitLabel =
            el.type === "resistor"
              ? "Ω"
              : el.type === "capacitor"
              ? "F"
              : el.type === "inductor"
              ? "H"
              : el.type === "voltage_source"
              ? isAc
                ? "V RMS"
                : "V"
              : el.type === "current_source"
              ? isAc
                ? "A RMS"
                : "A"
              : "";

          const gainLabel =
            el.type === "vcvs"
              ? "Gain μ (V/V)"
              : el.type === "vccs"
              ? "Transconductance g_m (S)"
              : el.type === "ccvs"
              ? "Transresistance r_m (Ω)"
              : "Gain β (A/A)";

          return (
            <div
              key={`${idx}-${el.id}`}
              className="grid grid-cols-12 gap-2 items-end rounded-md border bg-muted/20 p-2.5"
            >
              <div className="col-span-4 sm:col-span-2 space-y-1">
                <label className="text-[11px] text-muted-foreground">ID</label>
                <Input
                  value={el.id}
                  disabled={disabled}
                  onChange={(e) => updateElement(idx, { id: e.target.value })}
                  className="h-8 text-xs font-mono"
                  placeholder="R1"
                />
              </div>

              <div className="col-span-8 sm:col-span-3 space-y-1">
                <label className="text-[11px] text-muted-foreground">Type</label>
                <select
                  value={el.type}
                  disabled={disabled}
                  onChange={(e) =>
                    updateElement(idx, { type: e.target.value as CircuitElementType })
                  }
                  className="h-8 w-full rounded-md border border-input bg-background px-2 text-xs focus:outline-none focus:ring-1 focus:ring-ring"
                >
                  {(Object.keys(ELEMENT_TYPE_LABELS) as CircuitElementType[]).map((t) => (
                    <option key={t} value={t}>
                      {ELEMENT_TYPE_LABELS[t]}
                    </option>
                  ))}
                </select>
              </div>

              <div className="col-span-4 sm:col-span-1 space-y-1">
                <label className="text-[11px] text-muted-foreground">Node+</label>
                <Input
                  value={el.nodeP}
                  disabled={disabled}
                  onChange={(e) => updateElement(idx, { nodeP: e.target.value })}
                  className="h-8 text-xs font-mono"
                  placeholder="a"
                />
              </div>

              <div className="col-span-4 sm:col-span-1 space-y-1">
                <label className="text-[11px] text-muted-foreground">Node-</label>
                <Input
                  value={el.nodeN}
                  disabled={disabled}
                  onChange={(e) => updateElement(idx, { nodeN: e.target.value })}
                  className="h-8 text-xs font-mono"
                  placeholder="0"
                />
              </div>

              {/* Type-specific parameters */}
              {(el.type === "resistor" ||
                el.type === "capacitor" ||
                el.type === "inductor") && (
                <div className="col-span-8 sm:col-span-4 space-y-1">
                  <label className="text-[11px] text-muted-foreground">
                    Value ({unitLabel})
                  </label>
                  <Input
                    value={el.value}
                    disabled={disabled}
                    onChange={(e) => updateElement(idx, { value: e.target.value })}
                    className="h-8 text-xs font-mono"
                  />
                </div>
              )}

              {el.type === "impedance" && (
                <>
                  <div className="col-span-4 sm:col-span-2 space-y-1">
                    <label className="text-[11px] text-muted-foreground">R (Ω)</label>
                    <Input
                      value={el.impRe}
                      disabled={disabled}
                      onChange={(e) => updateElement(idx, { impRe: e.target.value })}
                      className="h-8 text-xs font-mono"
                    />
                  </div>
                  <div className="col-span-4 sm:col-span-2 space-y-1">
                    <label className="text-[11px] text-muted-foreground">jX (Ω)</label>
                    <Input
                      value={el.impIm}
                      disabled={disabled}
                      onChange={(e) => updateElement(idx, { impIm: e.target.value })}
                      className="h-8 text-xs font-mono"
                    />
                  </div>
                </>
              )}

              {(el.type === "voltage_source" || el.type === "current_source") && (
                <>
                  <div
                    className={
                      isAc
                        ? "col-span-4 sm:col-span-2 space-y-1"
                        : "col-span-8 sm:col-span-4 space-y-1"
                    }
                  >
                    <label className="text-[11px] text-muted-foreground">
                      Value ({unitLabel})
                    </label>
                    <Input
                      value={el.value}
                      disabled={disabled}
                      onChange={(e) => updateElement(idx, { value: e.target.value })}
                      className="h-8 text-xs font-mono"
                    />
                  </div>
                  {isAc && (
                    <div className="col-span-4 sm:col-span-2 space-y-1">
                      <label className="text-[11px] text-muted-foreground">Phase (°)</label>
                      <Input
                        value={el.phaseDeg}
                        disabled={disabled}
                        onChange={(e) => updateElement(idx, { phaseDeg: e.target.value })}
                        className="h-8 text-xs font-mono"
                      />
                    </div>
                  )}
                </>
              )}

              {(el.type === "vcvs" || el.type === "vccs") && (
                <>
                  <div className="col-span-3 sm:col-span-1 space-y-1">
                    <label className="text-[11px] text-muted-foreground">Ctrl+</label>
                    <Input
                      value={el.ctrlP}
                      disabled={disabled}
                      onChange={(e) => updateElement(idx, { ctrlP: e.target.value })}
                      className="h-8 text-xs font-mono"
                    />
                  </div>
                  <div className="col-span-3 sm:col-span-1 space-y-1">
                    <label className="text-[11px] text-muted-foreground">Ctrl-</label>
                    <Input
                      value={el.ctrlN}
                      disabled={disabled}
                      onChange={(e) => updateElement(idx, { ctrlN: e.target.value })}
                      className="h-8 text-xs font-mono"
                    />
                  </div>
                  <div className="col-span-6 sm:col-span-2 space-y-1">
                    <label className="text-[11px] text-muted-foreground">{gainLabel}</label>
                    <Input
                      value={el.gain}
                      disabled={disabled}
                      onChange={(e) => updateElement(idx, { gain: e.target.value })}
                      className="h-8 text-xs font-mono"
                    />
                  </div>
                </>
              )}

              {(el.type === "ccvs" || el.type === "cccs") && (
                <>
                  <div className="col-span-4 sm:col-span-2 space-y-1">
                    <label className="text-[11px] text-muted-foreground">Ctrl El ID</label>
                    <Input
                      value={el.ctrlElementId}
                      disabled={disabled}
                      onChange={(e) => updateElement(idx, { ctrlElementId: e.target.value })}
                      className="h-8 text-xs font-mono"
                      placeholder="R1"
                    />
                  </div>
                  <div className="col-span-4 sm:col-span-2 space-y-1">
                    <label className="text-[11px] text-muted-foreground">{gainLabel}</label>
                    <Input
                      value={el.gain}
                      disabled={disabled}
                      onChange={(e) => updateElement(idx, { gain: e.target.value })}
                      className="h-8 text-xs font-mono"
                    />
                  </div>
                </>
              )}

              <div className="col-span-4 sm:col-span-1 flex justify-end">
                <Button
                  type="button"
                  variant="ghost"
                  size="icon"
                  disabled={disabled || draft.elements.length <= 1}
                  onClick={() => removeElement(idx)}
                  aria-label={`Remove ${el.id}`}
                  className="h-8 w-8 text-muted-foreground hover:text-destructive"
                >
                  <Trash2 className="h-4 w-4" />
                </Button>
              </div>
            </div>
          );
        })}
      </div>

      <Button
        type="button"
        variant="outline"
        size="sm"
        disabled={disabled}
        onClick={addElement}
        className="gap-1.5"
      >
        <Plus className="h-3.5 w-3.5" />
        Add Element
      </Button>
    </div>
  );
};
