import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";

import { MonitorDashboard } from "./MonitorDashboard";
import type { CheckResult, Monitor } from "../../types/monitor";

const monitor: Monitor = {
  id: 1,
  name: "Production site",
  url: "https://example.com/",
  interval_seconds: 300,
  timeout_seconds: 10,
  expected_status_code: 200,
  failure_threshold: 2,
  is_active: true,
  created_at: "2026-12-03T00:00:00Z",
  updated_at: "2026-12-03T00:00:00Z",
};

const passedCheck: CheckResult = {
  id: 8,
  monitor_id: monitor.id,
  checked_at: "2026-12-03T00:01:00Z",
  success: true,
  status_code: 200,
  response_time_ms: 42,
  error_message: null,
};

function jsonResponse(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

function mockApi(options: {
  monitors?: Monitor[];
  createResponse?: Response;
  checkResponse?: Response;
  listError?: boolean;
}) {
  return vi.spyOn(globalThis, "fetch").mockImplementation(async (input, init) => {
    const url = new URL(String(input));
    if (url.pathname === "/api/v1/health") {
      return jsonResponse({ status: "ok", environment: "test" });
    }
    if (url.pathname === "/api/v1/monitors" && init?.method === "POST") {
      return options.createResponse ?? jsonResponse(monitor, 201);
    }
    if (/^\/api\/v1\/monitors\/\d+\/checks$/.test(url.pathname) && init?.method === "POST") {
      return options.checkResponse ?? jsonResponse(passedCheck, 201);
    }
    if (url.pathname === "/api/v1/monitors" && options.listError) {
      return jsonResponse({ detail: "Could not load monitors" }, 503);
    }
    if (url.pathname === "/api/v1/monitors") {
      return jsonResponse(options.monitors ?? []);
    }
    return jsonResponse({ detail: "Not found" }, 404);
  });
}

afterEach(() => vi.restoreAllMocks());

it("shows the empty state when there are no saved monitors", async () => {
  mockApi({});

  render(<MonitorDashboard />);

  expect(await screen.findByText("No monitors yet")).toBeInTheDocument();
  expect(screen.getByLabelText("0 monitors")).toBeInTheDocument();
});

it("lists saved monitor configuration", async () => {
  mockApi({ monitors: [monitor] });

  render(<MonitorDashboard />);

  expect(await screen.findByRole("heading", { name: "Production site" })).toBeInTheDocument();
  expect(screen.getByText("https://example.com/")).toBeInTheDocument();
  expect(screen.getByText("Every 5m · expects HTTP 200")).toBeInTheDocument();
  expect(screen.getByText("Active")).toBeInTheDocument();
});

it("runs a manual check and displays its saved result", async () => {
  const fetchMock = mockApi({ monitors: [monitor] });

  render(<MonitorDashboard />);

  fireEvent.click(await screen.findByRole("button", { name: "Check now" }));

  expect(await screen.findByRole("status")).toHaveTextContent(
    "Last run: Check passed · HTTP 200 · 42 ms",
  );
  expect(fetchMock).toHaveBeenCalledWith(
    expect.stringContaining("/api/v1/monitors/1/checks"),
    expect.objectContaining({ method: "POST" }),
  );
});

it("displays a failed check result returned by the API", async () => {
  const failedCheck: CheckResult = {
    ...passedCheck,
    success: false,
    status_code: 503,
    error_message: "Expected HTTP 200, received HTTP 503.",
  };
  mockApi({ monitors: [monitor], checkResponse: jsonResponse(failedCheck, 201) });

  render(<MonitorDashboard />);
  fireEvent.click(await screen.findByRole("button", { name: "Check now" }));

  expect(await screen.findByRole("status")).toHaveTextContent(
    "Last run: Check failed · HTTP 503 · 42 ms · Expected HTTP 200, received HTTP 503.",
  );
});

it("submits monitor configuration and adds the saved result to the list", async () => {
  const fetchMock = mockApi({});

  render(<MonitorDashboard />);
  await screen.findByText("No monitors yet");

  fireEvent.change(screen.getByLabelText("Name"), { target: { value: "  Staging API  " } });
  fireEvent.change(screen.getByLabelText("Website or API URL"), {
    target: { value: "https://staging.example.com/health" },
  });
  fireEvent.change(screen.getByLabelText(/Check interval/), {
    target: { value: "600" },
  });
  fireEvent.click(screen.getByRole("button", { name: "Add monitor" }));

  expect(await screen.findByRole("heading", { name: "Production site" })).toBeInTheDocument();
  await waitFor(() =>
    expect(fetchMock).toHaveBeenCalledWith(
      expect.stringContaining("/api/v1/monitors"),
      expect.objectContaining({ method: "POST" }),
    ),
  );
  const createCall = fetchMock.mock.calls.find(([, init]) => init?.method === "POST");
  expect(createCall).toBeDefined();
  expect(JSON.parse(String(createCall?.[1]?.body))).toMatchObject({
    name: "Staging API",
    url: "https://staging.example.com/health",
    interval_seconds: 600,
    timeout_seconds: 10,
    expected_status_code: 200,
    failure_threshold: 2,
    is_active: true,
  });
  expect(screen.getByLabelText("Name")).toHaveValue("");
});

it("shows API errors when monitor loading fails and can retry", async () => {
  const fetchMock = mockApi({ listError: true });

  render(<MonitorDashboard />);

  expect(await screen.findByRole("alert")).toHaveTextContent("Could not load monitors");
  fetchMock.mockImplementation(async (input) => {
    const url = new URL(String(input));
    return jsonResponse(url.pathname.endsWith("/health") ? { status: "ok" } : [monitor]);
  });
  fireEvent.click(screen.getByRole("button", { name: "Try again" }));

  expect(await screen.findByRole("heading", { name: "Production site" })).toBeInTheDocument();
});

it("shows validation errors returned by the API", async () => {
  mockApi({
    createResponse: jsonResponse(
      { detail: [{ loc: ["body", "url"], msg: "URL contains credentials" }] },
      422,
    ),
  });

  render(<MonitorDashboard />);
  await screen.findByText("No monitors yet");
  fireEvent.change(screen.getByLabelText("Name"), { target: { value: "Example" } });
  fireEvent.change(screen.getByLabelText("Website or API URL"), {
    target: { value: "https://example.com" },
  });
  fireEvent.click(screen.getByRole("button", { name: "Add monitor" }));

  expect(await screen.findByRole("alert")).toHaveTextContent("URL contains credentials");
});
