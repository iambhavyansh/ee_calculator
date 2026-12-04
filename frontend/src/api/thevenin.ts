import { apiClient } from "./client";
import { TheveninRequest, TheveninResponse } from "./types";

export async function calculateThevenin(
  payload: TheveninRequest
): Promise<TheveninResponse> {
  const response = await apiClient.post<TheveninResponse>(
    "/circuits/thevenin",
    payload
  );
  return response.data;
}
