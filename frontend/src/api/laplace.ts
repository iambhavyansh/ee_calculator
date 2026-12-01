import { apiClient } from "./client";
import { LaplaceRequest, LaplaceResponse } from "./types";

export async function calculateLaplace(
  payload: LaplaceRequest
): Promise<LaplaceResponse> {
  const response = await apiClient.post<LaplaceResponse>("/signals/laplace", payload);
  return response.data;
}

