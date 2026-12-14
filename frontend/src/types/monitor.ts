export interface MonitorCreate {
  name: string;
  url: string;
  interval_seconds: number;
  timeout_seconds: number;
  expected_status_code: number;
  failure_threshold: number;
  is_active: boolean;
}

export interface Monitor extends MonitorCreate {
  id: number;
  created_at: string;
  updated_at: string;
}

export interface CheckResult {
  id: number;
  monitor_id: number;
  checked_at: string;
  success: boolean;
  status_code: number | null;
  response_time_ms: number | null;
  error_message: string | null;
}

export interface CheckHistoryParams {
  limit?: number;
  offset?: number;
  hours?: number;
}
