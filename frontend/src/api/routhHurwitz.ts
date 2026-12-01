import { apiClient } from "./client";
import { RouthHurwitzRequest, RouthHurwitzResponse } from "./types";

export async function calculateRouthHurwitz(
  request: RouthHurwitzRequest
): Promise<RouthHurwitzResponse> {
  const response = await apiClient.post<RouthHurwitzResponse>("/control/routh-hurwitz", request);
  return response.data;
}

