import { useState } from "react";
import { calculateThevenin } from "@/api/thevenin";
import {
  TableWrapper,
  TheveninCharacteristicPlotData,
  TheveninRequest,
  TheveninResults,
  WarningItem,
} from "@/api/types";
import { extractApiErrorMessage } from "@/hooks/useAsyncJob";
import {
  CircuitNetlistDraft,
  buildNetlistPayload,
  netlistToDraft,
} from "@/features/circuits/components/CircuitNetlistEditor";

export type PortSpecMode = "terminals" | "load_element";

export interface TheveninDraft {
  netlist: CircuitNetlistDraft;
  portMode: PortSpecMode;
  terminalPos: string;
  terminalNeg: string;
  loadElementId: string;
}

export interface TheveninPreset {
  id: string;
  label: string;
  draft: TheveninDraft;
}

export const THEVENIN_PRESETS: TheveninPreset[] = [
  {
    id: "dc_divider_load",
    label: "DC Divider + Load (24 V)",
    draft: {
      netlist: netlistToDraft({
        mode: "dc",
        elements: [
          { id: "V1", type: "voltage_source", node_p: "n1", node_n: "0", value: 24 },
          { id: "R1", type: "resistor", node_p: "n1", node_n: "a", value: 4 },
          { id: "R2", type: "resistor", node_p: "a", node_n: "0", value: 12 },
          { id: "RL", type: "resistor", node_p: "a", node_n: "0", value: 3 },
        ],
      }),
      portMode: "load_element",
      terminalPos: "a",
      terminalNeg: "0",
      loadElementId: "RL",
    },
  },
  {
    id: "dc_vccs_bridge",
    label: "DC Active VCCS",
    draft: {
      netlist: netlistToDraft({
        mode: "dc",
        elements: [
          { id: "V1", type: "voltage_source", node_p: "n1", node_n: "0", value: 10 },
          { id: "R1", type: "resistor", node_p: "n1", node_n: "a", value: 4 },
          { id: "R2", type: "resistor", node_p: "a", node_n: "0", value: 4 },
          { id: "G1", type: "vccs", node_p: "a", node_n: "0", ctrl_p: "a", ctrl_n: "0", gain: 0.25 },
        ],
      }),
      portMode: "terminals",
      terminalPos: "a",
      terminalNeg: "0",
      loadElementId: "",
    },
  },
  {
    id: "ac_rlc_phasor",
    label: "AC Phasor RLC (159.15 Hz)",
    draft: {
      netlist: netlistToDraft({
        mode: "ac",
        frequency_hz: 159.15494309,
        elements: [
          { id: "V1", type: "voltage_source", node_p: "n1", node_n: "0", value: 10, phase_deg: 0 },
          { id: "R1", type: "resistor", node_p: "n1", node_n: "n2", value: 100 },
          { id: "L1", type: "inductor", node_p: "n2", node_n: "a", value: 0.1 },
          { id: "C1", type: "capacitor", node_p: "a", node_n: "0", value: 0.00001 },
        ],
      }),
      portMode: "terminals",
      terminalPos: "a",
      terminalNeg: "0",
      loadElementId: "",
    },
  },
  {
    id: "ccvs_negative_r",
    label: "CCVS Negative R_th",
    draft: {
      netlist: netlistToDraft({
        mode: "dc",
        elements: [
          { id: "I1", type: "current_source", node_p: "0", node_n: "a", value: 3 },
          { id: "R1", type: "resistor", node_p: "a", node_n: "b", value: 10 },
          { id: "H1", type: "ccvs", node_p: "b", node_n: "0", ctrl_element_id: "R1", gain: -15 },
        ],
      }),
      portMode: "terminals",
      terminalPos: "a",
      terminalNeg: "0",
      loadElementId: "",
    },
  },
];

const INITIAL_DRAFT: TheveninDraft = THEVENIN_PRESETS[0].draft;

export function buildTheveninRequest(draft: TheveninDraft): TheveninRequest {
  const netlist = buildNetlistPayload(draft.netlist);
  if (draft.portMode === "terminals") {
    const pos = draft.terminalPos.trim();
    const neg = draft.terminalNeg.trim();
    if (!pos || !neg) {
      throw new Error("Both positive and negative terminal nodes must be specified.");
    }
    return { netlist, terminal_nodes: [pos, neg] };
  }
  const lid = draft.loadElementId.trim();
  if (!lid) {
    throw new Error("Select or enter a Load Element ID.");
  }
  return { netlist, load_element_id: lid };
}

export function useTheveninCalculation() {
  const [draft, setDraft] = useState<TheveninDraft>(INITIAL_DRAFT);
  const [loading, setLoading] = useState(false);
  const [results, setResults] = useState<TheveninResults | null>(null);
  const [plotData, setPlotData] = useState<TheveninCharacteristicPlotData | null>(null);
  const [tables, setTables] = useState<TableWrapper[]>([]);
  const [warnings, setWarnings] = useState<WarningItem[]>([]);
  const [generalError, setGeneralError] = useState<string | null>(null);

  const handleCalculate = async (overrideDraft?: TheveninDraft) => {
    const activeDraft = overrideDraft ?? draft;
    setLoading(true);
    setGeneralError(null);
    setWarnings([]);

    try {
      const payload = buildTheveninRequest(activeDraft);
      const response = await calculateThevenin(payload);
      setResults(response.results);
      const plot = response.plots.find((p) => p.id === "thevenin_characteristic");
      setPlotData(plot ? (plot.data as unknown as TheveninCharacteristicPlotData) : null);
      setTables(response.tables ?? []);
      setWarnings(response.warnings ?? []);
    } catch (err) {
      if (err instanceof Error && !("isAxiosError" in err)) {
        setGeneralError(err.message);
      } else {
        const parsed = extractApiErrorMessage(err);
        setGeneralError(parsed.message);
      }
      setResults(null);
      setPlotData(null);
      setTables([]);
    } finally {
      setLoading(false);
    }
  };

  const applyPreset = (preset: TheveninPreset) => {
    setDraft(preset.draft);
    setGeneralError(null);
  };

  const handleReset = () => {
    setDraft(INITIAL_DRAFT);
    setResults(null);
    setPlotData(null);
    setTables([]);
    setWarnings([]);
    setGeneralError(null);
  };

  return {
    draft,
    setDraft,
    loading,
    results,
    plotData,
    tables,
    warnings,
    generalError,
    handleCalculate,
    applyPreset,
    handleReset,
  };
}
