import { apiClient } from "./client";
import { FourierSeriesRequest, FourierSeriesResponse } from "./types";

export async function calculateFourierSeries(
  payload: FourierSeriesRequest
): Promise<FourierSeriesResponse> {
  const response = await apiClient.post<FourierSeriesResponse>(
    "/signals/fourier-series",
    payload
  );
  return response.data;
}

