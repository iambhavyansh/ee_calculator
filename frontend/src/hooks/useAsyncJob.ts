import { useCallback, useEffect, useRef, useState } from "react";
import axios from "axios";
import { fetchJobStatus } from "@/api/jobs";
import {
  AcceptedJobResponse,
  ErrorResponse,
  JobState,
  ResponseEnvelope,
} from "@/api/types";

export interface UseAsyncJobOptions {
  storageKey: string;
  pollIntervalMs?: number;
}

export interface UseAsyncJobReturn<TResult> {
  jobId: string | null;
  previousJobId: string | null;
  jobState: JobState | null;
  isPolling: boolean;
  transientNotice: string | null;
  jobError: string | null;
  startTrackingJob: (accepted: AcceptedJobResponse) => void;
  checkPreviousJob: () => Promise<ResponseEnvelope<TResult> | null>;
  clearSavedJobId: () => void;
  stopPolling: () => void;
  onJobCompleted: (callback: (envelope: ResponseEnvelope<TResult>) => void) => void;
}

function readStoredJobId(storageKey: string): string | null {
  try {
    return window.localStorage.getItem(`${storageKey}:job_id`);
  } catch {
    return null;
  }
}

function writeStoredJobId(storageKey: string, jobId: string | null): void {
  try {
    const key = `${storageKey}:job_id`;
    if (jobId) {
      window.localStorage.setItem(key, jobId);
    } else {
      window.localStorage.removeItem(key);
    }
  } catch {
    // Ignore storage quota or private-mode errors
  }
}

export function extractApiErrorMessage(err: unknown): {
  code?: string;
  message: string;
  retryAfter?: string;
  fields?: { path: (string | number)[]; message: string }[];
} {
  if (axios.isAxiosError(err)) {
    const status = err.response?.status;
    const data = err.response?.data as ErrorResponse | undefined;
    const headers = err.response?.headers as Record<string, string> | undefined;
    const retryAfter = headers?.["retry-after"] || headers?.["Retry-After"];

    if (status === 429 || data?.error?.code === "QUEUE_FULL") {
      const waitHint = retryAfter ? ` Retry after ${retryAfter} seconds.` : "";
      return {
        code: "QUEUE_FULL",
        message: `${data?.error?.message || "The server is busy."}${waitHint}`,
        retryAfter,
      };
    }

    if (status === 410 || data?.error?.code === "JOB_UNAVAILABLE") {
      return {
        code: "JOB_UNAVAILABLE",
        message: data?.error?.message || "This calculation result is no longer available.",
      };
    }

    if (data?.error) {
      return {
        code: data.error.code,
        message: data.error.message,
        fields: data.error.fields,
      };
    }
  }

  return {
    message: err instanceof Error ? err.message : "Network error communicating with backend.",
  };
}

/**
 * Reusable async job polling hook implementing Contract §5.4 and Architecture §9.4-9.6:
 * - Polls every 2 seconds while queued/running
 * - Never auto-resumes on page reload; exposes manual checkPreviousJob()
 * - Survives transient polling errors with a user-visible notice
 * - Cleans up active timers cleanly on unmount
 */
export function useAsyncJob<TResult>({
  storageKey,
  pollIntervalMs = 2000,
}: UseAsyncJobOptions): UseAsyncJobReturn<TResult> {
  const [jobId, setJobId] = useState<string | null>(null);
  const [previousJobId, setPreviousJobId] = useState<string | null>(() =>
    readStoredJobId(storageKey)
  );
  const [jobState, setJobState] = useState<JobState | null>(null);
  const [isPolling, setIsPolling] = useState(false);
  const [transientNotice, setTransientNotice] = useState<string | null>(null);
  const [jobError, setJobError] = useState<string | null>(null);

  const timerRef = useRef<ReturnType<typeof setInterval> | null>(null);
  const mountedRef = useRef(true);
  const completedCallbackRef = useRef<((envelope: ResponseEnvelope<TResult>) => void) | null>(
    null
  );

  const onJobCompleted = useCallback(
    (callback: (envelope: ResponseEnvelope<TResult>) => void) => {
      completedCallbackRef.current = callback;
    },
    []
  );

  const stopPolling = useCallback(() => {
    if (timerRef.current !== null) {
      clearInterval(timerRef.current);
      timerRef.current = null;
    }
    if (mountedRef.current) {
      setIsPolling(false);
    }
  }, []);

  const clearSavedJobId = useCallback(() => {
    writeStoredJobId(storageKey, null);
    if (mountedRef.current) {
      setPreviousJobId(null);
    }
  }, [storageKey]);

  const pollOnce = useCallback(
    async (targetJobId: string): Promise<ResponseEnvelope<TResult> | null> => {
      try {
        const status = await fetchJobStatus<TResult>(targetJobId);
        if (!mountedRef.current) return null;

        if (!status || !status.job_state) {
          setTransientNotice("Malformed server status response; retrying...");
          return null;
        }

        setTransientNotice(null);
        setJobState(status.job_state);

        if (status.job_state === "completed" && status.result) {
          stopPolling();
          completedCallbackRef.current?.(status.result);
          return status.result;
        }

        if (status.job_state === "failed") {
          stopPolling();
          const msg =
            status.error?.code === "CALCULATION_TIMEOUT"
              ? `Calculation timed out: ${status.error.message}`
              : status.error?.message || "Asynchronous calculation failed.";
          setJobError(msg);
          return null;
        }

        return null;
      } catch (err) {
        if (!mountedRef.current) return null;
        const parsed = extractApiErrorMessage(err);
        if (parsed.code === "JOB_UNAVAILABLE") {
          stopPolling();
          clearSavedJobId();
          setJobState(null);
          setJobError(parsed.message);
          return null;
        }
        // Transient network / 5xx error -> keep polling and show notice
        setTransientNotice("Temporary connection issue while checking job status. Retrying...");
        return null;
      }
    },
    [clearSavedJobId, stopPolling]
  );

  const beginPolling = useCallback(
    (targetJobId: string) => {
      stopPolling();
      setJobId(targetJobId);
      setIsPolling(true);
      setTransientNotice(null);
      setJobError(null);

      timerRef.current = setInterval(() => {
        void pollOnce(targetJobId);
      }, pollIntervalMs);
    },
    [pollIntervalMs, pollOnce, stopPolling]
  );

  const startTrackingJob = useCallback(
    (accepted: AcceptedJobResponse) => {
      writeStoredJobId(storageKey, accepted.job_id);
      setPreviousJobId(accepted.job_id);
      setJobState(accepted.job_state);
      beginPolling(accepted.job_id);
    },
    [beginPolling, storageKey]
  );

  const checkPreviousJob = useCallback(async (): Promise<ResponseEnvelope<TResult> | null> => {
    const saved = previousJobId || readStoredJobId(storageKey);
    if (!saved) return null;

    setJobId(saved);
    setJobError(null);
    setTransientNotice(null);
    const immediate = await pollOnce(saved);
    if (!mountedRef.current) return immediate;

    // Only keep polling if it returned queued/running (pollOnce didn't stopPolling)
    return immediate;
  }, [pollOnce, previousJobId, storageKey]);

  useEffect(() => {
    mountedRef.current = true;
    return () => {
      mountedRef.current = false;
      if (timerRef.current !== null) {
        clearInterval(timerRef.current);
        timerRef.current = null;
      }
    };
  }, []);

  return {
    jobId,
    previousJobId,
    jobState,
    isPolling,
    transientNotice,
    jobError,
    startTrackingJob,
    checkPreviousJob,
    clearSavedJobId,
    stopPolling,
    onJobCompleted,
  };
}

