import { apiClient } from "./client";
import { ConvolutionPostResponse, ConvolutionRequest } from "./types";

export async function calculateConvolution(
  payload: ConvolutionRequest
): Promise<ConvolutionPostResponse> {
  const response = await apiClient.post<ConvolutionPostResponse>(
    "/signals/convolution",
    payload
  );
  return response.data;
}

