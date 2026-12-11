import type { CheckResult, Monitor, MonitorCreate } from "../types/monitor";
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
