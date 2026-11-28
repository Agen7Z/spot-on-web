import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";

test("shows Continue with Google on the public demo homepage", async ({ page }) => {
  await page.route("**/api/v1/auth/session", (route) => route.fulfill({ status: 401 }));
  await page.route("**/api/v1/auth/methods", (route) => route.fulfill({
    json: { google: true, password: false, local: false, public_demo: true },
  }));
  await page.goto("/");
  await expect(page.getByRole("link", { name: "Continue with Google" }))
    .toHaveAttribute("href", "/api/v1/auth/google/start");
});

test("sets up the public forecast and edits its period log without transmitting dates", async ({ page }) => {
  const requests: string[] = [];
  let signedIn = true;
  await page.clock.setFixedTime(new Date("2025-04-02T12:00:00Z"));
  await page.route("**/api/**", (route) => {
    const request = route.request();
    requests.push(`${request.url()} ${request.postData() ?? ""}`);
    if (request.url().endsWith("/auth/session") && signedIn) return route.fulfill({
      json: {
        user: { id: "fixture", email: "fixture@example.com", demo: true, login_method: "google", public_demo: true },
        csrf_token: "fixture", onboarded: true,
      },
    });
    if (request.url().endsWith("/auth/session")) return route.fulfill({ status: 401 });
    if (request.url().endsWith("/auth/logout")) {
      signedIn = false;
      return route.fulfill({ status: 204 });
    }
    if (request.url().endsWith("/privacy/consents")) return route.fulfill({ json: [] });
    if (request.url().endsWith("/auth/methods")) return route.fulfill({
      json: { google: true, password: false, local: false, public_demo: true },
    });
    return route.fulfill({ status: 404 });
  });
  await page.goto("/home");
  await expect(page.getByRole("heading", { name: "Predict your next period" })).toBeVisible();
  await page.getByLabel("First start date").fill("2025-01-01");
  await page.getByLabel("Second start date").fill("2025-01-29");
  await page.getByLabel("Third start date").fill("2025-02-26");
  await page.getByRole("button", { name: "Save first three dates" }).click();
  await expect(page.getByRole("heading", { name: "Estimated next start" })).toBeVisible();
  expect((await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21aa"]).analyze()).violations).toEqual([]);
  await expect(page.getByText("March 26, 2025", { exact: true })).toBeVisible();
  await page.getByRole("link", { name: "Open period log" }).click();
  await expect(page.getByRole("listitem")).toHaveCount(3);

  await page.getByRole("button", { name: "Log a period" }).click();
  await page.getByLabel("Start date", { exact: true }).fill("2025-03-27");
  await page.getByRole("button", { name: "Save period" }).click();
  await expect(page.getByText("Ongoing", { exact: true })).toBeVisible();
  await page.getByRole("button", { name: "Record end date" }).click();
  await page.getByLabel("End date", { exact: true }).fill("2025-03-30");
  await page.getByRole("button", { name: "Save period" }).click();
  await expect(page.getByText("Ended Mar 30, 2025", { exact: true })).toBeVisible();
  await expect(page.getByText("Ongoing", { exact: true })).toHaveCount(0);
  await page.getByRole("button", { name: "Log a period" }).click();
  await page.getByLabel("Start date", { exact: true }).fill("2025-03-29");
  await page.getByRole("button", { name: "Save period" }).click();
  await expect(page.getByRole("alert")).toContainText("overlap another period");
  await page.getByRole("button", { name: "Cancel" }).click();
  await page.getByRole("button", { name: "Edit", exact: true }).first().click();
  await page.getByLabel("Start date", { exact: true }).fill("2025-03-26");
  await page.getByRole("button", { name: "Save period" }).click();
  const download = page.waitForEvent("download");
  await page.getByRole("button", { name: "Download period log" }).click();
  const logFile = await download;
  expect(logFile.suggestedFilename()).toBe("spot-on-period-log.json");
  await page.getByRole("link", { name: "View forecast" }).click();
  await expect(page.getByText("April 23, 2025", { exact: true })).toBeVisible();
  await expect(page.getByLabel("First start date")).toHaveCount(0);
  await page.getByRole("link", { name: "Open calendar" }).click();
  await expect(page.getByRole("button", { name: "Apr 23, 2025, estimated window" })).toBeVisible();
  await page.getByRole("button", { name: "Previous month" }).click();
  await expect(page.getByRole("button", { name: "Mar 26, 2025, recorded bleeding" })).toBeVisible();
  await page.getByRole("link", { name: "Insights", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Recorded cycle lengths" })).toBeVisible();
  await page.getByText("Chart data", { exact: true }).click();
  await expect(page.getByRole("row").filter({ hasText: "Mar 26, 2025" })).toContainText("28");
  await page.getByRole("link", { name: "Forecast", exact: true }).click();
  expect(requests.length).toBeGreaterThan(0);
  expect(requests.every((request) => request.endsWith("/api/v1/auth/session "))).toBe(true);
  expect(await page.evaluate(() => [localStorage.length, sessionStorage.length])).toEqual([0, 0]);
  await page.reload();
  await expect(page.getByLabel("First start date")).toHaveValue("");
  await page.getByText("Restore a downloaded log", { exact: true }).click();
  const fileInput = page.getByLabel("Spot-On period log file");
  await fileInput.setInputFiles({ name: "invalid.json", mimeType: "application/json", buffer: Buffer.from("{}") });
  await expect(page.getByRole("alert")).toContainText("Choose a Spot-On period log");
  await fileInput.setInputFiles(await logFile.path());
  await expect(page.getByText("April 23, 2025", { exact: true })).toBeVisible();
  await page.getByRole("link", { name: "Privacy", exact: true }).last().click();
  await page.getByRole("main").getByRole("button", { name: "Sign out", exact: true }).click();
  await expect(page.getByRole("link", { name: "Continue with Google" })).toBeVisible();
});

test("reports an unavailable service and supports keyboard retry", async ({ page }) => {
  let ready = false;
  await page.route("**/api/v1/health/ready", (route) =>
    ready
      ? route.fulfill({ json: { status: "ready" } })
      : route.fulfill({ status: 503 }),
  );

  await page.goto("/setup");
  await expect(page.getByRole("heading", { name: "Spot-On" })).toBeVisible();
  await expect(page.getByRole("status")).toHaveText("The local service is unavailable.");
  ready = true;
  await page.getByRole("button", { name: "Check again" }).focus();
  await page.keyboard.press("Enter");
  await expect(page.getByRole("status")).toHaveText("API and database connected.");
});

test("browser reaches the API and PostgreSQL via the same-origin proxy", async ({ page }) => {
  test.skip(!process.env.SPOT_ON_TEST_DATABASE_URL, "Requires the disposable PostgreSQL database.");
  await page.goto("/setup");
  await expect(page.getByRole("status")).toHaveText("API and database connected.");
});
