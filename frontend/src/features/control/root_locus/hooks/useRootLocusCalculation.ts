import { useState } from "react";
import axios from "axios";
import { calculateRootLocus } from "@/api/rootLocus";
import {
  ErrorResponse,
  RootLocusPlotData,
  RootLocusRequest,
  RootLocusResults,
  SystemInput,
  WarningItem,
} from "@/api/types";

export function useRootLocusCalculation() {
  // Model state
  const [systemType, setSystemType] = useState<"tf" | "ss">("tf");
  const [domain, setDomain] = useState<"continuous" | "discrete">("continuous");
  const [dt, setDt] = useState<number | null>(null);

  // Transfer Function state (default 1 / ((s+1)(s+2)(s+3)))
  const [numerator, setNumerator] = useState<number[]>([1]);
  const [denominator, setDenominator] = useState<number[]>([1, 6, 11, 6]);

  // State Space state (default n=2)
  const [ssN, setSsN] = useState<number>(2);
  const [ssA, setSsA] = useState<number[][]>([
    [0, 1],
    [-2, -3],
  ]);
  const [ssB, setSsB] = useState<number[][]>([[0], [1]]);
  const [ssC, setSsC] = useState<number[][]>([[1, 0]]);
  const [ssD, setSsD] = useState<number[][]>([[0]]);

  // Optional gain range overrides
  const [gainStart, setGainStart] = useState<string>("");
  const [gainEnd, setGainEnd] = useState<string>("");
  const [numPoints, setNumPoints] = useState<string>("");

  // Output state
  const [loading, setLoading] = useState<boolean>(false);
  const [results, setResults] = useState<RootLocusResults | null>(null);
  const [plotData, setPlotData] = useState<RootLocusPlotData | null>(null);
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
    setNumerator([1]);
    setDenominator([1, 6, 11, 6]);
    setSsN(2);
    setSsA([
      [0, 1],
      [-2, -3],
    ]);
    setSsB([[0], [1]]);
    setSsC([[1, 0]]);
    setSsD([[0]]);
    setGainStart("");
    setGainEnd("");
    setNumPoints("");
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

      const parsedStart = gainStart.trim() !== "" ? parseFloat(gainStart) : null;
      const parsedEnd = gainEnd.trim() !== "" ? parseFloat(gainEnd) : null;
      const parsedPoints = numPoints.trim() !== "" ? parseInt(numPoints, 10) : null;

      const requestPayload: RootLocusRequest = {
        system,
        gain_start: parsedStart !== null && !isNaN(parsedStart) ? parsedStart : null,
        gain_end: parsedEnd !== null && !isNaN(parsedEnd) ? parsedEnd : null,
        num_points: parsedPoints !== null && !isNaN(parsedPoints) ? parsedPoints : null,
      };

      const response = await calculateRootLocus(requestPayload);

      setResults(response.results);
      if (response.plots && response.plots.length > 0) {
        setPlotData(response.plots[0].data as unknown as RootLocusPlotData);
      } else {
        setPlotData(null);
      }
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
    gainStart,
    setGainStart,
    gainEnd,
    setGainEnd,
    numPoints,
    setNumPoints,
    loading,
    results,
    plotData,
    warnings,
    generalError,
    fieldErrors,
    handleCalculate,
    handleReset,
  };
}

