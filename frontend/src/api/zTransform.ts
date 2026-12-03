import { apiClient } from "./client";
import { ZTransformRequest, ZTransformResponse } from "./types";

export async function calculateZTransform(
  payload: ZTransformRequest
): Promise<ZTransformResponse> {
  const response = await apiClient.post<ZTransformResponse>(
    "/signals/z-transform",
    payload
  );
  return response.data;
}
