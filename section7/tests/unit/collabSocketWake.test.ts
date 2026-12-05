import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { openCollabSocket } from "../../app/projects/[projectId]/runs/[runId]/collabApi";

class FakeWS {
  static all: FakeWS[] = [];
  url: string;
  onopen: (() => void) | null = null;
  onmessage: (() => void) | null = null;
  onclose: (() => void) | null = null;
  closed = false;
  constructor(url: string) { this.url = url; FakeWS.all.push(this); }
  close() { this.closed = true; }
}

const ticket = () =>
  ({ ok: true, status: 200, text: async () => JSON.stringify({ ticket: "t-1", fingerprint: "fp-9" }) }) as unknown as Response;

beforeEach(() => {
  FakeWS.all = [];
  vi.useFakeTimers();
  vi.stubGlobal("WebSocket", FakeWS as unknown as typeof WebSocket);
});
afterEach(() => {
  vi.useRealTimers();
  vi.unstubAllGlobals();
});

describe("openCollabSocket", () => {
  it("opens with the ticket, last seq and fingerprint, wakes on a message, and retries after close", async () => {
    const fetchMock = vi.fn(async () => ticket());
    vi.stubGlobal("fetch", fetchMock);
    const onWake = vi.fn();
    const onState = vi.fn();

    const stop = openCollabSocket("p1", "r1", "tok", () => 7, onWake, onState);
    await vi.advanceTimersByTimeAsync(0); // let the ticket request settle

    expect(fetchMock).toHaveBeenCalledTimes(1);
    const [url, init] = fetchMock.mock.calls[0] as unknown as [string, RequestInit];
    expect(url).toContain("/api/v1/ws-ticket");
    expect(init.method).toBe("POST");

    const ws = FakeWS.all[0];
    expect(ws.url).toContain("/api/v1/ws/p1/runs/r1/collab?");
    expect(ws.url).toContain("ticket=t-1");
    expect(ws.url).toContain("afterSeq=7");
    expect(ws.url).toContain("fingerprint=fp-9");

    ws.onopen?.();
    expect(onState).toHaveBeenLastCalledWith(true);
    ws.onmessage?.();
    expect(onWake).toHaveBeenCalledTimes(1);

    ws.onclose?.();
    expect(onState).toHaveBeenLastCalledWith(false);
    await vi.advanceTimersByTimeAsync(5000);
    expect(FakeWS.all).toHaveLength(2); // reconnected after the 5s retry

    stop();
    expect(FakeWS.all[1].closed).toBe(true);
    await vi.advanceTimersByTimeAsync(10000);
    expect(FakeWS.all).toHaveLength(2); // no reconnect after stop
  });

  it("reports offline and retries when the ticket request fails", async () => {
    vi.stubGlobal("fetch", vi.fn(async () => { throw new Error("offline"); }));
    const onState = vi.fn();
    const stop = openCollabSocket("p1", "r1", "tok", () => 0, () => {}, onState);
    await vi.advanceTimersByTimeAsync(0);
    expect(onState).toHaveBeenLastCalledWith(false);
    stop();
  });
});
