import { apiClient } from "./client";
import { RootLocusRequest, RootLocusResponse } from "./types";

export async function calculateRootLocus(request: RootLocusRequest): Promise<RootLocusResponse> {
  const response = await apiClient.post<RootLocusResponse>("/control/root-locus", request);
  return response.data;
}

