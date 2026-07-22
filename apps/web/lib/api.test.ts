import { api } from "./api";

describe("API client", () => {
  afterEach(() => vi.restoreAllMocks());

  it("surfaces the server detail on non-success responses", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response(JSON.stringify({ detail: "worker unavailable" }), {
        status: 503,
        headers: { "Content-Type": "application/json" },
      })
    );

    await expect(api.health.get()).rejects.toMatchObject({
      name: "ApiError",
      status: 503,
      message: "worker unavailable",
    });
  });
});
