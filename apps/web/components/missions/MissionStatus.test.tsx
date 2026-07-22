import { render, screen } from "@testing-library/react";

import { MissionStatus } from "./MissionStatus";

describe("MissionStatus", () => {
  it.each(["queued", "failed"] as const)("renders the %s state", (status) => {
    render(<MissionStatus status={status} />);
    expect(screen.getByText(status, { exact: false })).toBeInTheDocument();
  });
});
