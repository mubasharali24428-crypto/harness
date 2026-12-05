import { afterEach, describe, expect, it, vi } from "vitest";
import { remindHandoff } from "../../app/projects/[projectId]/runs/[runId]/collabApi";

const ok = (body: unknown) =>
  ({ ok: true, status: 200, text: async () => JSON.stringify(body) }) as unknown as Response;

afterEach(() => vi.unstubAllGlobals());

describe("remindHandoff", () => {
  it("POSTs to the remind route with the bearer token and returns the parsed body", async () => {
    const fetchMock = vi.fn(async () => ok({ handoffId: "h-1", reminded: "eng2" }));
    vi.stubGlobal("fetch", fetchMock);

    const out = await remindHandoff("run-1", "tok", "h-1");

    expect(out).toEqual({ handoffId: "h-1", reminded: "eng2" });
    const [url, init] = fetchMock.mock.calls[0] as unknown as [string, RequestInit];
    expect(url).toContain("/api/v1/orchestrator/runs/run-1/handoff/h-1/remind");
    expect(init.method).toBe("POST");
    expect((init.headers as Record<string, string>).authorization).toBe("Bearer tok");
    expect(init.body).toBe("{}");
  });

  it("encodes the handoff id in the path", async () => {
    const fetchMock = vi.fn(async () => ok({ handoffId: "a/b", reminded: "eng2" }));
    vi.stubGlobal("fetch", fetchMock);
    await remindHandoff("run-1", "tok", "a/b");
    const [url] = fetchMock.mock.calls[0] as unknown as [string];
    expect(url).toContain("/handoff/a%2Fb/remind");
  });
});
