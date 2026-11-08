import { render, screen } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";

import { HealthStatus } from "./HealthStatus";

afterEach(() => vi.restoreAllMocks());

it("shows the backend status once the health check succeeds", async () => {
  vi.spyOn(globalThis, "fetch").mockResolvedValue(
    new Response(JSON.stringify({ status: "ok", environment: "test" })),
  );

  render(<HealthStatus />);

  expect(await screen.findByText("Backend status: ok")).toBeInTheDocument();
});

it("shows an error when the backend is unreachable", async () => {
  vi.spyOn(globalThis, "fetch").mockRejectedValue(new Error("network"));

  render(<HealthStatus />);

  expect(await screen.findByText("Backend unreachable")).toBeInTheDocument();
});
