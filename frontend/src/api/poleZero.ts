import { apiClient } from "./client";
import { PoleZeroRequest, PoleZeroResponse } from "./types";

export async function calculatePoleZero(request: PoleZeroRequest): Promise<PoleZeroResponse> {
  const response = await apiClient.post<PoleZeroResponse>("/control/pole-zero", request);
  return response.data;
}

