import { useState } from "react";
import axios from "axios";
import { calculateSsToTf } from "@/api/ssToTf";
import {
  ErrorResponse,
  StateSpaceInput,
  StateSpaceToTfRequest,
  StateSpaceToTfResults,
  WarningItem,
} from "@/api/types";

export function useStateSpaceToTfCalculation() {
  const [domain, setDomain] = useState<"continuous" | "discrete">("continuous");
  const [dt, setDt] = useState<number | null>(null);

  // State Space state (default n=2 -> 1 / (s^2 + 3s + 2))
  const [ssN, setSsN] = useState<number>(2);
  const [ssA, setSsA] = useState<number[][]>([
    [0, 1],
    [-2, -3],
  ]);
  const [ssB, setSsB] = useState<number[][]>([[0], [1]]);
  const [ssC, setSsC] = useState<number[][]>([[1, 0]]);
  const [ssD, setSsD] = useState<number[][]>([[0]]);

  // Output state
  const [loading, setLoading] = useState<boolean>(false);
  const [results, setResults] = useState<StateSpaceToTfResults | null>(null);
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
    setDomain("continuous");
    setDt(null);
    setSsN(2);
    setSsA([
      [0, 1],
      [-2, -3],
    ]);
    setSsB([[0], [1]]);
    setSsC([[1, 0]]);
    setSsD([[0]]);
    setFieldErrors({});
    setGeneralError(null);
  };

  const handleCalculate = async () => {
    setLoading(true);
    setGeneralError(null);
    setFieldErrors({});

    try {
      const system: StateSpaceInput = {
        type: "ss",
        A: ssA,
        B: ssB,
        C: ssC,
        D: ssD,
        dt: domain === "discrete" ? dt : null,
      };

      const requestPayload: StateSpaceToTfRequest = { system };
      const response = await calculateSsToTf(requestPayload);

      setResults(response.results);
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
    domain,
    setDomain,
    dt,
    setDt,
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
    warnings,
    generalError,
    fieldErrors,
    handleCalculate,
    handleReset,
  };
}

