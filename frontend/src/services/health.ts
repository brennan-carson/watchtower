import type { HealthResponse } from "../types/health";
import { apiGet } from "./api";

export function fetchHealth(): Promise<HealthResponse> {
  return apiGet<HealthResponse>("/api/v1/health");
}
