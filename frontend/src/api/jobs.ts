import { apiClient } from "./client";
import { JobStatusResponse } from "./types";

export async function fetchJobStatus<TResult = unknown>(
  jobId: string
): Promise<JobStatusResponse<TResult>> {
  const response = await apiClient.get<JobStatusResponse<TResult>>(
    `/jobs/${encodeURIComponent(jobId)}`
  );
  return response.data;
}

