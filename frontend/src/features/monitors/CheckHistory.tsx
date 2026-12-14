import { useEffect, useState } from "react";
import type { CheckResult, CheckHistoryParams } from "../../types/monitor";
import { fetchCheckHistory } from "../../services/monitors";
import styles from "./CheckHistory.module.css";

interface CheckHistoryProps {
  monitorId: number;
  hours?: number;
}

export function CheckHistory({ monitorId, hours = 24 }: CheckHistoryProps) {
  const [checks, setChecks] = useState<CheckResult[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;

    (async () => {
      try {
        const params: CheckHistoryParams = { hours, limit: 100 };
        const data = await fetchCheckHistory(monitorId, params);
        if (!cancelled) {
          setChecks(data);
          setError(null);
        }
      } catch (err) {
        if (!cancelled) {
          setError(err instanceof Error ? err.message : "Failed to load check history");
        }
      } finally {
        if (!cancelled) {
          setLoading(false);
        }
      }
    })();

    return () => {
      cancelled = true;
    };
  }, [monitorId, hours]);

  const calculateUptime = (): number => {
    if (checks.length === 0) return 0;
    const successCount = checks.filter((check) => check.success).length;
    return Math.round((successCount / checks.length) * 100);
  };

  if (loading) {
    return <div className={styles.container}>Loading check history...</div>;
  }

  if (error) {
    return <div className={styles.error}>Error: {error}</div>;
  }

  if (checks.length === 0) {
    return <div className={styles.container}>No checks found for this period.</div>;
  }

  const uptime = calculateUptime();

  return (
    <div className={styles.container}>
      <div className={styles.header}>
        <h3>Check History ({hours}h)</h3>
        <div className={styles.uptime}>
          Uptime:{" "}
          <span
            className={uptime >= 95 ? styles.good : uptime >= 90 ? styles.warning : styles.critical}
          >
            {uptime}%
          </span>
        </div>
      </div>

      <div className={styles.checks}>
        {checks.map((check) => (
          <div
            key={check.id}
            className={`${styles.check} ${check.success ? styles.success : styles.failure}`}
          >
            <div className={styles.checkStatus}>
              <span className={styles.icon}>{check.success ? "✓" : "✗"}</span>
              <div className={styles.details}>
                <div className={styles.timestamp}>
                  {new Date(check.checked_at).toLocaleString()}
                </div>
                <div className={styles.info}>
                  {check.status_code !== null && (
                    <span className={styles.statusCode}>HTTP {check.status_code}</span>
                  )}
                  {check.response_time_ms !== null && (
                    <span className={styles.responseTime}>{check.response_time_ms}ms</span>
                  )}
                </div>
              </div>
            </div>
            {check.error_message && <div className={styles.error}>{check.error_message}</div>}
          </div>
        ))}
      </div>
    </div>
  );
}
