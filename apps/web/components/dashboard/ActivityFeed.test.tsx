import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import { vi } from "vitest";

import { api } from "@/lib/api";
import { ActivityFeed } from "./ActivityFeed";

describe("ActivityFeed", () => {
  it("shows only execution facts returned by the API", async () => {
    vi.spyOn(api.missions, "list").mockResolvedValue({
      items: [
        {
          id: "one",
          title: "Completed mission",
          status: "completed",
          priority: "medium",
          confidence_score: null,
          cost_usd: null,
          created_at: "2026-01-01T00:00:00Z",
          completed_at: "2026-01-01T00:01:00Z",
        },
      ],
      total: 1,
      page: 1,
      page_size: 10,
    });
    const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    render(
      <QueryClientProvider client={client}>
        <ActivityFeed />
      </QueryClientProvider>
    );

    expect(await screen.findByText("Mission completed.")).toBeInTheDocument();
    expect(screen.queryByText(/80%/)).not.toBeInTheDocument();
    expect(screen.queryByText(/rate limit/)).not.toBeInTheDocument();
  });
});
