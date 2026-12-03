import { apiClient } from "./client";
import {
  DifferentialEquationPostResponse,
  DifferentialEquationRequest,
} from "./types";

export async function calculateDifferentialEquation(
  payload: DifferentialEquationRequest
): Promise<DifferentialEquationPostResponse> {
  const response = await apiClient.post<DifferentialEquationPostResponse>(
    "/signals/differential-equation",
    payload
  );
  return response.data;
}
