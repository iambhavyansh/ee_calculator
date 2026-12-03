import { apiClient } from "./client";
import { SamplingRequest, SamplingResponse } from "./types";

export async function calculateSampling(
  payload: SamplingRequest
): Promise<SamplingResponse> {
  const response = await apiClient.post<SamplingResponse>(
    "/signals/sampling",
    payload
  );
  return response.data;
}
