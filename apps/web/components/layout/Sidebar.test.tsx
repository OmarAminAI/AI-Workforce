import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import { vi } from "vitest";

import { api } from "@/lib/api";
import { Sidebar } from "./Sidebar";

vi.mock("next/navigation", () => ({ usePathname: () => "/" }));

function renderSidebar() {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={client}>
      <Sidebar />
    </QueryClientProvider>
  );
}

describe("Sidebar", () => {
  afterEach(() => vi.restoreAllMocks());

  it("reports runtime active only from the worker heartbeat", async () => {
    vi.spyOn(api.health, "get").mockResolvedValue({
      status: "ok",
      version: "1",
      env: "test",
      uptime_seconds: 1,
      checks: { worker: "ok" },
    });
    renderSidebar();
    expect(await screen.findByText("Runtime Active")).toBeInTheDocument();
    expect(screen.getAllByText("Soon").length).toBeGreaterThan(0);
  });

  it("does not claim activity when the heartbeat is stale", async () => {
    vi.spyOn(api.health, "get").mockResolvedValue({
      status: "degraded",
      version: "1",
      env: "test",
      uptime_seconds: 1,
      checks: { worker: "stale" },
    });
    renderSidebar();
    expect(await screen.findByText("Runtime Unavailable")).toBeInTheDocument();
  });
});
