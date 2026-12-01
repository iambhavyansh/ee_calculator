import { useState } from "react";
import axios from "axios";
import { calculateTimeDomain } from "@/api/timeDomain";
import {
  ErrorResponse,
  SystemInput,
  TimeDomainInputSignal,
  TimeDomainPlotData,
  TimeDomainRequest,
  TimeDomainResults,
  WarningItem,
} from "@/api/types";

export function useTimeDomainCalculation() {
  // Model state
  const [systemType, setSystemType] = useState<"tf" | "ss">("tf");
  const [domain, setDomain] = useState<"continuous" | "discrete">("continuous");
  const [dt, setDt] = useState<number | null>(null);
  const [loopMode, setLoopMode] = useState<"open_loop" | "unity_closed_loop">("open_loop");

  // Transfer Function state (default 25 / (s^2 + 4s + 25))
  const [numerator, setNumerator] = useState<number[]>([25]);
  const [denominator, setDenominator] = useState<number[]>([1, 4, 25]);

  // State Space state (default n=2)
  const [ssN, setSsN] = useState<number>(2);
  const [ssA, setSsA] = useState<number[][]>([
    [0, 1],
    [-25, -4],
  ]);
  const [ssB, setSsB] = useState<number[][]>([[0], [25]]);
  const [ssC, setSsC] = useState<number[][]>([[1, 0]]);
  const [ssD, setSsD] = useState<number[][]>([[0]]);
  const [initialState, setInitialState] = useState<number[]>([0, 0]);

  // Input signal builder state
  const [inputType, setInputType] = useState<
    "step" | "impulse" | "ramp" | "sine" | "square" | "expression"
  >("step");
  const [amplitude, setAmplitude] = useState<number>(1);
  const [slope, setSlope] = useState<number>(1);
  const [freqValue, setFreqValue] = useState<number>(1);
  const [freqUnit, setFreqUnit] = useState<"rad/s" | "Hz">("rad/s");
  const [phaseDeg, setPhaseDeg] = useState<number>(0);
  const [dutyCycle, setDutyCycle] = useState<number>(0.5);
  const [expression, setExpression] = useState<string>("sin(2*pi*t) + 0.5*u(t)");

  // Time grid options
  const [tStart, setTStart] = useState<string>("");
  const [tEnd, setTEnd] = useState<string>("");
  const [numPoints, setNumPoints] = useState<string>("500");

  // Output state
  const [loading, setLoading] = useState<boolean>(false);
  const [results, setResults] = useState<TimeDomainResults | null>(null);
  const [plotData, setPlotData] = useState<TimeDomainPlotData | null>(null);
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
    const newX0: number[] = Array.from({ length: newN }, (_, i) =>
      i < initialState.length ? initialState[i] : 0
    );

    setSsA(newA);
    setSsB(newB);
    setSsC(newC);
    setInitialState(newX0);
  };

  const handleReset = () => {
    setSystemType("tf");
    setDomain("continuous");
    setDt(null);
    setLoopMode("open_loop");
    setNumerator([25]);
    setDenominator([1, 4, 25]);
    setSsN(2);
    setSsA([
      [0, 1],
      [-25, -4],
    ]);
    setSsB([[0], [25]]);
    setSsC([[1, 0]]);
    setSsD([[0]]);
    setInitialState([0, 0]);
    setInputType("step");
    setAmplitude(1);
    setSlope(1);
    setFreqValue(1);
    setFreqUnit("rad/s");
    setPhaseDeg(0);
    setDutyCycle(0.5);
    setExpression("sin(2*pi*t) + 0.5*u(t)");
    setTStart("");
    setTEnd("");
    setNumPoints("500");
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

      const freqRad = freqUnit === "Hz" ? freqValue * 2 * Math.PI : freqValue;
      let inputSignal: TimeDomainInputSignal;
      switch (inputType) {
        case "step":
          inputSignal = { type: "step", amplitude };
          break;
        case "impulse":
          inputSignal = { type: "impulse", amplitude };
          break;
        case "ramp":
          inputSignal = { type: "ramp", slope };
          break;
        case "sine":
          inputSignal = {
            type: "sine",
            amplitude,
            frequency_rad: freqRad,
            phase_deg: phaseDeg,
          };
          break;
        case "square":
          inputSignal = {
            type: "square",
            amplitude,
            frequency_rad: freqRad,
            duty_cycle: dutyCycle,
          };
          break;
        case "expression":
          inputSignal = { type: "expression", expression };
          break;
      }

      const parsedStart = tStart.trim() !== "" ? parseFloat(tStart) : null;
      const parsedEnd = tEnd.trim() !== "" ? parseFloat(tEnd) : null;
      const parsedPoints = numPoints.trim() !== "" ? parseInt(numPoints, 10) : null;

      const requestPayload: TimeDomainRequest = {
        system,
        loop_mode: loopMode,
        input_signal: inputSignal,
        initial_state: systemType === "ss" ? initialState : null,
        t_start: parsedStart !== null && !isNaN(parsedStart) ? parsedStart : null,
        t_end: parsedEnd !== null && !isNaN(parsedEnd) ? parsedEnd : null,
        num_points:
          domain === "continuous" && parsedPoints !== null && !isNaN(parsedPoints)
            ? parsedPoints
            : null,
      };

      const response = await calculateTimeDomain(requestPayload);

      setResults(response.results);
      if (response.plots && response.plots.length > 0) {
        setPlotData(response.plots[0].data as unknown as TimeDomainPlotData);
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
    loopMode,
    setLoopMode,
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
    initialState,
    setInitialState,
    inputType,
    setInputType,
    amplitude,
    setAmplitude,
    slope,
    setSlope,
    freqValue,
    setFreqValue,
    freqUnit,
    setFreqUnit,
    phaseDeg,
    setPhaseDeg,
    dutyCycle,
    setDutyCycle,
    expression,
    setExpression,
    tStart,
    setTStart,
    tEnd,
    setTEnd,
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

