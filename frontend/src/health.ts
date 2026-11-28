export async function checkReadiness(signal: AbortSignal): Promise<void> {
  const response = await fetch("/api/v1/health/ready", { cache: "no-store", signal });
  if (!response.ok) {
    throw new Error("The API is unavailable.");
  }
  const payload: unknown = await response.json();
  if (typeof payload !== "object" || payload === null ||
      !("status" in payload) || payload.status !== "ready") {
    throw new Error("The API did not return a readiness result.");
  }
}
