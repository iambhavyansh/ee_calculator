import { apiClient } from "./client";
import { WaveformRequest, WaveformResponse } from "./types";

export async function calculateWaveform(
  payload: WaveformRequest
): Promise<WaveformResponse> {
  const response = await apiClient.post<WaveformResponse>(
    "/signals/waveform",
    payload
  );
  return response.data;
}
