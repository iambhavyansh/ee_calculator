import { useState } from "react";
import axios from "axios";
import { calculatePoleZero } from "@/api/poleZero";
import {
  ErrorResponse,
  PoleZeroPlotData,
  PoleZeroRequest,
  PoleZeroResults,
  SystemInput,
  TableWrapper,
  WarningItem,
} from "@/api/types";

export function usePoleZeroCalculation() {
  // Model state
  const [systemType, setSystemType] = useState<"tf" | "ss">("tf");
  const [domain, setDomain] = useState<"continuous" | "discrete">("continuous");
  const [dt, setDt] = useState<number | null>(null);

  // Transfer Function state (default (s + 2) / (s^2 + 4s + 13))
  const [numerator, setNumerator] = useState<number[]>([1, 2]);
  const [denominator, setDenominator] = useState<number[]>([1, 4, 13]);

  // State Space state (default n=2)
  const [ssN, setSsN] = useState<number>(2);
  const [ssA, setSsA] = useState<number[][]>([
    [0, 1],
    [-13, -4],
  ]);
  const [ssB, setSsB] = useState<number[][]>([[0], [1]]);
  const [ssC, setSsC] = useState<number[][]>([[2, 1]]);
  const [ssD, setSsD] = useState<number[][]>([[0]]);

  // Output calculation state
  const [loading, setLoading] = useState<boolean>(false);
  const [results, setResults] = useState<PoleZeroResults | null>(null);
  const [plotData, setPlotData] = useState<PoleZeroPlotData | null>(null);
  const [tables, setTables] = useState<TableWrapper[]>([]);
  const [warnings, setWarnings] = useState<WarningItem[]>([]);
  const [generalError, setGeneralError] = useState<string | null>(null);
  const [fieldErrors, setFieldErrors] = useState<Record<string, string>>({});

  const handleSsDimensionChange = (newN: number) => {
    if (newN < 1 || newN > 6) return;
    setSsN(newN);

    const newA: number[][] = Array.from({ length: newN }, (_, i) =>
      Array.from({ length: newN }, (_, j) =>
        i < ssA.length && j < (ssA[i]?.length || 0) ? ssA[i][j] : 0
      )
    );
    const newB: number[][] = Array.from({ length: newN }, (_, i) => [
      i < ssB.length ? ssB[i][0] : 0,
    ]);
    const newC: number[][] = [
      Array.from({ length: newN }, (_, j) => (j < ssC[0].length ? ssC[0][j] : 0)),
    ];

    setSsA(newA);
    setSsB(newB);
    setSsC(newC);
  };

  const handleReset = () => {
    setSystemType("tf");
    setDomain("continuous");
    setDt(null);
    setNumerator([1, 2]);
    setDenominator([1, 4, 13]);
    setSsN(2);
    setSsA([
      [0, 1],
      [-13, -4],
    ]);
    setSsB([[0], [1]]);
    setSsC([[2, 1]]);
    setSsD([[0]]);
    setFieldErrors({});
    setGeneralError(null);
  };

  const handleCalculate = async () => {
    setLoading(true);
    setGeneralError(null);
    setFieldErrors({});

    try {
      let system: SystemInput;
      if (systemType === "tf") {
        system = {
          type: "tf",
          numerator,
          denominator,
          dt: domain === "discrete" ? dt : null,
        };
      } else {
        system = {
          type: "ss",
          A: ssA,
          B: ssB,
          C: ssC,
          D: ssD,
          dt: domain === "discrete" ? dt : null,
        };
      }

      const requestPayload: PoleZeroRequest = { system };
      const response = await calculatePoleZero(requestPayload);

      setResults(response.results);
      if (response.plots && response.plots.length > 0) {
        setPlotData(response.plots[0].data as unknown as PoleZeroPlotData);
      } else {
        setPlotData(null);
      }
      setTables(response.tables || []);
      setWarnings(response.warnings || []);
    } catch (err: unknown) {
      if (axios.isAxiosError(err) && err.response) {
        const errData = err.response.data as ErrorResponse;
        if (errData && errData.error) {
          setGeneralError(errData.error.message);

          if (errData.error.fields && errData.error.fields.length > 0) {
            const mapped: Record<string, string> = {};
            errData.error.fields.forEach((f) => {
              const pathKey = f.path.join(".");
              mapped[pathKey] = f.message;
            });
            setFieldErrors(mapped);
          }
        } else {
          setGeneralError(`Calculation failed with status ${err.response.status}.`);
        }
      } else {
        setGeneralError("Network error: Could not reach the calculation service.");
      }
    } finally {
      setLoading(false);
    }
  };

  return {
    systemType,
    setSystemType,
    domain,
    setDomain,
    dt,
    setDt,
    numerator,
    setNumerator,
    denominator,
    setDenominator,
    ssN,
    handleSsDimensionChange,
    ssA,
    ssB,
    ssC,
    ssD,
    setSsMatrices: (A: number[][], B: number[][], C: number[][], D: number[][]) => {
      setSsA(A);
      setSsB(B);
      setSsC(C);
      setSsD(D);
    },
    loading,
    results,
    plotData,
    tables,
    warnings,
    generalError,
    fieldErrors,
    handleCalculate,
    handleReset,
  };
}

