import { apiClient } from "./client";
import { TimeDomainRequest, TimeDomainResponse } from "./types";

export async function calculateTimeDomain(
  request: TimeDomainRequest
): Promise<TimeDomainResponse> {
  const response = await apiClient.post<TimeDomainResponse>("/control/time-domain", request);
  return response.data;
}

