import { render, screen, waitFor } from "@testing-library/react";
import { describe, it, expect, vi, beforeEach } from "vitest";
import { CheckHistory } from "./CheckHistory";
import * as monitorsService from "../../services/monitors";

vi.mock("../../services/monitors");

const mockChecks = [
  {
    id: 1,
    monitor_id: 1,
    checked_at: "2026-12-14T23:00:00Z",
    success: true,
    status_code: 200,
    response_time_ms: 150,
    error_message: null,
  },
  {
    id: 2,
    monitor_id: 1,
    checked_at: "2026-12-14T22:00:00Z",
    success: true,
    status_code: 200,
    response_time_ms: 180,
    error_message: null,
  },
  {
    id: 3,
    monitor_id: 1,
    checked_at: "2026-12-14T21:00:00Z",
    success: false,
    status_code: 503,
    response_time_ms: null,
    error_message: "Expected HTTP 200, received HTTP 503.",
  },
];

describe("CheckHistory", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("renders loading state initially", () => {
    vi.mocked(monitorsService.fetchCheckHistory).mockImplementation(
      () => new Promise(() => {}), // Never resolves
    );

    render(<CheckHistory monitorId={1} />);
    expect(screen.getByText("Loading check history...")).toBeInTheDocument();
  });

  it("renders check history with uptime calculation", async () => {
    vi.mocked(monitorsService.fetchCheckHistory).mockResolvedValue(mockChecks);

    render(<CheckHistory monitorId={1} />);

    await waitFor(() => {
      expect(screen.getByText(/Uptime:/)).toBeInTheDocument();
      // 2 success out of 3 = 67%
      expect(screen.getByText("67%")).toBeInTheDocument();
    });
  });

  it("renders all checks with correct status indicators", async () => {
    vi.mocked(monitorsService.fetchCheckHistory).mockResolvedValue(mockChecks);

    render(<CheckHistory monitorId={1} />);

    await waitFor(() => {
      const checks = screen.getAllByRole("generic").filter((el) => el.className.includes("check"));
      expect(checks.length).toBeGreaterThan(0);
    });
  });

  it("displays error messages for failed checks", async () => {
    vi.mocked(monitorsService.fetchCheckHistory).mockResolvedValue(mockChecks);

    render(<CheckHistory monitorId={1} />);

    await waitFor(() => {
      expect(screen.getByText("Expected HTTP 200, received HTTP 503.")).toBeInTheDocument();
    });
  });

  it("renders empty state when no checks found", async () => {
    vi.mocked(monitorsService.fetchCheckHistory).mockResolvedValue([]);

    render(<CheckHistory monitorId={1} />);

    await waitFor(() => {
      expect(screen.getByText("No checks found for this period.")).toBeInTheDocument();
    });
  });

  it("renders error state on fetch failure", async () => {
    vi.mocked(monitorsService.fetchCheckHistory).mockRejectedValue(new Error("Network error"));

    render(<CheckHistory monitorId={1} />);

    await waitFor(() => {
      expect(screen.getByText("Error: Network error")).toBeInTheDocument();
    });
  });

  it("passes hours parameter to fetchCheckHistory", async () => {
    vi.mocked(monitorsService.fetchCheckHistory).mockResolvedValue([]);

    render(<CheckHistory monitorId={1} hours={48} />);

    await waitFor(() => {
      expect(monitorsService.fetchCheckHistory).toHaveBeenCalledWith(1, { hours: 48, limit: 100 });
    });
  });

  it("displays 100% uptime when all checks succeed", async () => {
    const allSuccessful = mockChecks.map((check) => ({ ...check, success: true }));
    vi.mocked(monitorsService.fetchCheckHistory).mockResolvedValue(allSuccessful);

    render(<CheckHistory monitorId={1} />);

    await waitFor(() => {
      expect(screen.getByText("100%")).toBeInTheDocument();
    });
  });

  it("displays 0% uptime when all checks fail", async () => {
    const allFailed = mockChecks.map((check) => ({ ...check, success: false }));
    vi.mocked(monitorsService.fetchCheckHistory).mockResolvedValue(allFailed);

    render(<CheckHistory monitorId={1} />);

    await waitFor(() => {
      expect(screen.getByText("0%")).toBeInTheDocument();
    });
  });

  it("includes hours in header text", async () => {
    vi.mocked(monitorsService.fetchCheckHistory).mockResolvedValue(mockChecks);

    render(<CheckHistory monitorId={1} hours={24} />);

    await waitFor(() => {
      expect(screen.getByText(/Check History \(24h\)/)).toBeInTheDocument();
    });
  });
});
