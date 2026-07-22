import { render, screen } from "@testing-library/react";

import { MissionResultPanel } from "./MissionResultPanel";

describe("MissionResultPanel", () => {
  it("renders reports, research, critique, and partial failures", () => {
    render(
      <MissionResultPanel
        result={{
          task_outputs: {
            research: {
              summary: "Verified research summary",
              findings: [
                {
                  title: "Primary finding",
                  snippet: "Evidence returned by the agent",
                  source: "https://example.com/source",
                },
              ],
            },
            write: {
              title: "Writer report",
              sections: [{ heading: "Executive Summary", content: "Report content" }],
            },
            review: {
              confidence_score: 0.91,
              checks: { has_research: true },
              recommendations: ["Keep sources current"],
            },
          },
          completed_task_ids: ["one"],
          failed_tasks: [{ task_id: "two", name: "follow-up", error: "provider error" }],
          skipped_task_ids: ["three"],
        }}
      />
    );

    expect(screen.getByText("Writer report")).toBeInTheDocument();
    expect(screen.getByText("Verified research summary")).toBeInTheDocument();
    expect(screen.getByText("91%")).toBeInTheDocument();
    expect(screen.getAllByText(/provider error/).length).toBeGreaterThan(0);
    expect(screen.getByText(/1 dependent task/)).toBeInTheDocument();
    expect(screen.getByText("Raw JSON")).toBeInTheDocument();
  });
});
