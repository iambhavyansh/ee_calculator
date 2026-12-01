import { apiClient } from "./client";
import { BodeRequest, BodeResponse } from "./types";

export async function calculateBode(request: BodeRequest): Promise<BodeResponse> {
  const response = await apiClient.post<BodeResponse>("/control/bode", request);
  return response.data;
}

