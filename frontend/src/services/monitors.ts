import type { CheckHistoryParams, CheckResult, Monitor, MonitorCreate } from "../types/monitor";
import { apiGet, apiPost } from "./api";

export function fetchMonitors(): Promise<Monitor[]> {
  return apiGet<Monitor[]>("/api/v1/monitors");
}

export function createMonitor(monitor: MonitorCreate): Promise<Monitor> {
  return apiPost<Monitor>("/api/v1/monitors", monitor);
}

export function runMonitorCheck(monitorId: number): Promise<CheckResult> {
  return apiPost<CheckResult>(`/api/v1/monitors/${monitorId}/checks`, {});
}

export function fetchCheckHistory(
  monitorId: number,
  params?: CheckHistoryParams,
): Promise<CheckResult[]> {
  const searchParams = new URLSearchParams();
  if (params?.limit !== undefined) searchParams.append("limit", params.limit.toString());
  if (params?.offset !== undefined) searchParams.append("offset", params.offset.toString());
  if (params?.hours !== undefined) searchParams.append("hours", params.hours.toString());

  const query = searchParams.toString();
  const url = `/api/v1/monitors/${monitorId}/checks${query ? `?${query}` : ""}`;
  return apiGet<CheckResult[]>(url);
}
