import { useEffect, useState, type FormEvent } from "react";

import { CheckHistory } from "./CheckHistory";
import { HealthStatus } from "../health/HealthStatus";
import { createMonitor, fetchMonitors, runMonitorCheck } from "../../services/monitors";
import type { CheckResult, Monitor, MonitorCreate } from "../../types/monitor";
import styles from "./MonitorDashboard.module.css";

const initialForm: MonitorCreate = {
  name: "",
  url: "",
  interval_seconds: 300,
  timeout_seconds: 10,
  expected_status_code: 200,
  failure_threshold: 2,
  is_active: true,
};

export function MonitorDashboard() {
  const [monitors, setMonitors] = useState<Monitor[]>([]);
  const [checkResults, setCheckResults] = useState<Record<number, CheckResult>>({});
  const [checkErrors, setCheckErrors] = useState<Record<number, string>>({});
  const [checkingIds, setCheckingIds] = useState<Set<number>>(() => new Set());
  const [expandedHistoryIds, setExpandedHistoryIds] = useState<Set<number>>(() => new Set());
  const [form, setForm] = useState<MonitorCreate>(initialForm);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [formError, setFormError] = useState<string | null>(null);

  async function loadMonitors() {
    setLoading(true);
    setLoadError(null);
    try {
      setMonitors(await fetchMonitors());
    } catch (error) {
      setLoadError(error instanceof Error ? error.message : "Unable to load monitors.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    let active = true;
    fetchMonitors()
      .then((items) => {
        if (active) setMonitors(items);
      })
      .catch((error: unknown) => {
        if (active) {
          setLoadError(error instanceof Error ? error.message : "Unable to load monitors.");
        }
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  function updateForm<K extends keyof MonitorCreate>(key: K, value: MonitorCreate[K]) {
    setForm((current) => ({ ...current, [key]: value }));
  }

  async function handleCheck(monitorId: number) {
    setCheckingIds((current) => new Set(current).add(monitorId));
    setCheckErrors((current) => {
      const next = { ...current };
      delete next[monitorId];
      return next;
    });
    try {
      const result = await runMonitorCheck(monitorId);
      setCheckResults((current) => ({ ...current, [monitorId]: result }));
    } catch (error) {
      setCheckErrors((current) => ({
        ...current,
        [monitorId]: error instanceof Error ? error.message : "Unable to run check.",
      }));
    } finally {
      setCheckingIds((current) => {
        const next = new Set(current);
        next.delete(monitorId);
        return next;
      });
    }
  }

  function toggleHistory(monitorId: number) {
    setExpandedHistoryIds((current) => {
      const next = new Set(current);
      if (next.has(monitorId)) {
        next.delete(monitorId);
      } else {
        next.add(monitorId);
      }
      return next;
    });
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSaving(true);
    setFormError(null);
    try {
      const monitor = await createMonitor({ ...form, name: form.name.trim() });
      setMonitors((current) => [...current, monitor].sort((a, b) => a.id - b.id));
      setForm(initialForm);
    } catch (error) {
      setFormError(error instanceof Error ? error.message : "Unable to create monitor.");
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className={styles.page}>
      <section className={styles.intro}>
        <div>
          <p className={styles.eyebrow}>YOUR STATUS, AT A GLANCE</p>
          <h1>Monitors</h1>
          <p className={styles.subtitle}>Add the websites and APIs you want Watchtower to track.</p>
        </div>
        <div className={styles.connection}>
          <span className={styles.connectionLabel}>API connection</span>
          <HealthStatus />
        </div>
      </section>

      <div className={styles.grid}>
        <section className={styles.panel} aria-labelledby="monitor-list-heading">
          <div className={styles.panelHeading}>
            <div>
              <p className={styles.eyebrow}>OVERVIEW</p>
              <h2 id="monitor-list-heading">Your monitors</h2>
            </div>
            <span className={styles.count} aria-label={`${monitors.length} monitors`}>
              {monitors.length}
            </span>
          </div>

          {loading && (
            <p role="status" className={styles.message}>
              Loading monitors…
            </p>
          )}
          {!loading && loadError && (
            <div className={styles.errorBlock}>
              <p role="alert">{loadError}</p>
              <button className={styles.secondaryButton} onClick={() => void loadMonitors()}>
                Try again
              </button>
            </div>
          )}
          {!loading && !loadError && monitors.length === 0 && (
            <div className={styles.emptyState}>
              <span className={styles.emptyIcon} aria-hidden="true">
                ◎
              </span>
              <h3>No monitors yet</h3>
              <p>Add your first website or API with the form.</p>
            </div>
          )}
          {!loading && !loadError && monitors.length > 0 && (
            <ul className={styles.monitorList}>
              {monitors.map((monitor) => {
                const checkResult = checkResults[monitor.id];
                const isHistoryExpanded = expandedHistoryIds.has(monitor.id);
                return (
                  <li className={styles.monitorCard} key={monitor.id}>
                    <span className={styles.monitorDot} aria-hidden="true" />
                    <div className={styles.monitorDetails}>
                      <h3>{monitor.name}</h3>
                      <a href={monitor.url} target="_blank" rel="noreferrer">
                        {monitor.url}
                      </a>
                      <p>
                        Every {formatInterval(monitor.interval_seconds)} · expects HTTP{" "}
                        {monitor.expected_status_code}
                      </p>
                      {checkResult && (
                        <p
                          className={
                            checkResult.success ? styles.checkSuccess : styles.checkFailure
                          }
                          role="status"
                        >
                          {formatCheckResult(checkResult)}
                        </p>
                      )}
                      {checkErrors[monitor.id] && (
                        <p className={styles.formError} role="alert">
                          {checkErrors[monitor.id]}
                        </p>
                      )}
                      {isHistoryExpanded && (
                        <div style={{ marginTop: "12px" }}>
                          <CheckHistory monitorId={monitor.id} hours={24} />
                        </div>
                      )}
                    </div>
                    <div className={styles.cardActions}>
                      <span className={monitor.is_active ? styles.activeBadge : styles.pausedBadge}>
                        {monitor.is_active ? "Active" : "Paused"}
                      </span>
                      <button
                        className={styles.checkButton}
                        disabled={checkingIds.has(monitor.id)}
                        onClick={() => void handleCheck(monitor.id)}
                        type="button"
                      >
                        {checkingIds.has(monitor.id) ? "Checking…" : "Check now"}
                      </button>
                      <button
                        className={styles.historyButton}
                        onClick={() => toggleHistory(monitor.id)}
                        type="button"
                        aria-expanded={isHistoryExpanded}
                      >
                        {isHistoryExpanded ? "Hide history" : "View history"}
                      </button>
                    </div>
                  </li>
                );
              })}
            </ul>
          )}
          <p className={styles.note}>
            Checks run only when requested. Results are saved. View check history for each monitor
            to see uptime and performance trends. Recurring checks are not scheduled yet.
          </p>
        </section>

        <section className={styles.panel} aria-labelledby="create-monitor-heading">
          <div className={styles.panelHeading}>
            <div>
              <p className={styles.eyebrow}>GET STARTED</p>
              <h2 id="create-monitor-heading">Add a monitor</h2>
            </div>
          </div>
          <form className={styles.form} onSubmit={handleSubmit}>
            <label className={styles.field}>
              <span>Name</span>
              <input
                autoComplete="off"
                maxLength={255}
                minLength={1}
                onChange={(event) => updateForm("name", event.target.value)}
                placeholder="Production website"
                required
                value={form.name}
              />
            </label>
            <label className={styles.field}>
              <span>Website or API URL</span>
              <input
                onChange={(event) => updateForm("url", event.target.value)}
                placeholder="https://example.com"
                required
                type="url"
                value={form.url}
              />
            </label>

            <div className={styles.formRow}>
              <label className={styles.field}>
                <span>Check interval (seconds)</span>
                <input
                  max={86400}
                  min={60}
                  onChange={(event) => updateForm("interval_seconds", Number(event.target.value))}
                  required
                  type="number"
                  value={form.interval_seconds}
                />
                <small>60 seconds to 24 hours</small>
              </label>
              <label className={styles.field}>
                <span>Timeout (seconds)</span>
                <input
                  max={30}
                  min={1}
                  onChange={(event) => updateForm("timeout_seconds", Number(event.target.value))}
                  required
                  type="number"
                  value={form.timeout_seconds}
                />
                <small>1 to 30 seconds</small>
              </label>
            </div>

            <div className={styles.formRow}>
              <label className={styles.field}>
                <span>Expected status code</span>
                <input
                  max={599}
                  min={100}
                  onChange={(event) =>
                    updateForm("expected_status_code", Number(event.target.value))
                  }
                  required
                  type="number"
                  value={form.expected_status_code}
                />
              </label>
              <label className={styles.field}>
                <span>Failures before incident</span>
                <input
                  max={10}
                  min={1}
                  onChange={(event) => updateForm("failure_threshold", Number(event.target.value))}
                  required
                  type="number"
                  value={form.failure_threshold}
                />
              </label>
            </div>

            <label className={styles.checkboxField}>
              <input
                checked={form.is_active}
                onChange={(event) => updateForm("is_active", event.target.checked)}
                type="checkbox"
              />
              <span>Enable this monitor</span>
            </label>

            {formError && (
              <p className={styles.formError} role="alert">
                {formError}
              </p>
            )}
            <button className={styles.submitButton} disabled={saving} type="submit">
              {saving ? "Adding monitor…" : "Add monitor"}
            </button>
            <p className={styles.formNote}>
              HTTP GET checks only. Credentials and request bodies aren’t supported.
            </p>
          </form>
        </section>
      </div>
    </div>
  );
}

function formatInterval(seconds: number): string {
  if (seconds % 3600 === 0) return `${seconds / 3600}h`;
  if (seconds % 60 === 0) return `${seconds / 60}m`;
  return `${seconds}s`;
}

function formatCheckResult(result: CheckResult): string {
  const outcome = result.success ? "Check passed" : "Check failed";
  const status = result.status_code === null ? "No HTTP response" : `HTTP ${result.status_code}`;
  const duration = result.response_time_ms === null ? "" : ` · ${result.response_time_ms} ms`;
  const detail = result.error_message ? ` · ${result.error_message}` : "";
  return `Last run: ${outcome} · ${status}${duration}${detail}`;
}
