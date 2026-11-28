import { chromium, devices } from "@playwright/test";
import { mkdir } from "node:fs/promises";
import process from "node:process";
import { fileURLToPath, URL } from "node:url";

const origin = process.argv[2] ?? "http://127.0.0.1:5173";
if (!["127.0.0.1", "localhost", "[::1]"].includes(new URL(origin).hostname)) {
  throw new Error("Capture screenshots from a loopback demo instance.");
}

const target = new URL("../../docs/screenshots/", import.meta.url);
await mkdir(target, { recursive: true });
const browser = await chromium.launch();
try {
  for (const [label, device] of Object.entries({ desktop: "Desktop Chrome", mobile: "Pixel 7" })) {
    const context = await browser.newContext({ ...devices[device], reducedMotion: "reduce" });
    const page = await context.newPage();
    await page.goto(origin);
    await page.getByRole("button", { name: "Try synthetic demo" }).click();
    await page.getByRole("heading", { name: "Your cycle at a glance" }).waitFor();
    await page.screenshot({ path: fileURLToPath(new URL(`dashboard-${label}.png`, target)), fullPage: true });
    if (label === "desktop") {
      await page.getByRole("link", { name: "Calendar", exact: true }).click();
      await page.getByRole("table", { name: "Cycle calendar" }).waitFor();
      await page.getByRole("heading", { name: "Periods in view" }).waitFor();
      await page.screenshot({ path: fileURLToPath(new URL("calendar-desktop.png", target)), fullPage: true });
    }
    await context.close();
  }
} finally {
  await browser.close();
}
