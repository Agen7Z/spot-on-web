import { afterEach, describe, expect, it, vi } from "vitest";
import { checkReadiness } from "./health";

afterEach(() => vi.unstubAllGlobals());

describe("checkReadiness", () => {
  it("uses the same-origin API and accepts its readiness response", async () => {
    const request = vi.fn().mockResolvedValue(Response.json({ status: "ready" }));
    vi.stubGlobal("fetch", request);
    const { signal } = new AbortController();

    await expect(checkReadiness(signal)).resolves.toBeUndefined();
    expect(request).toHaveBeenCalledWith("/api/v1/health/ready", { cache: "no-store", signal });
  });

  it("rejects a service outage", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(new Response(null, { status: 503 })));
    await expect(checkReadiness(new AbortController().signal)).rejects.toThrow("API is unavailable");
  });

  it("rejects an unexpected response body", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(Response.json({ status: "ok" })));
    await expect(checkReadiness(new AbortController().signal)).rejects.toThrow("readiness result");
  });
});
