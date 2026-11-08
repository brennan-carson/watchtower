import { useEffect, useState } from "react";

import { fetchHealth } from "../../services/health";
import type { HealthResponse } from "../../types/health";
import styles from "./HealthStatus.module.css";

export function HealthStatus() {
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    fetchHealth()
      .then(setHealth)
      .catch(() => setFailed(true));
  }, []);

  if (failed) return <p className={styles.down}>Backend unreachable</p>;
  if (!health) return <p>Checking backend...</p>;
  return <p className={styles.up}>Backend status: {health.status}</p>;
}
