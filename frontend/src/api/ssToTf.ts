import { apiClient } from "./client";
import { StateSpaceToTfRequest, StateSpaceToTfResponse } from "./types";

export async function calculateSsToTf(
  request: StateSpaceToTfRequest
): Promise<StateSpaceToTfResponse> {
  const response = await apiClient.post<StateSpaceToTfResponse>(
    "/control/state-space-to-transfer-function",
    request
  );
  return response.data;
}

