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

test("calculates the public forecast without sending or saving the dates", async ({ page }) => {
  const requests: string[] = [];
  await page.route("**/api/**", (route) => {
    const request = route.request();
    requests.push(`${request.url()} ${request.postData() ?? ""}`);
    if (request.url().endsWith("/auth/session")) return route.fulfill({
      json: {
        user: { id: "fixture", email: "fixture@example.com", demo: true, login_method: "google", public_demo: true },
        csrf_token: "fixture", onboarded: true,
      },
    });
    return route.fulfill({ status: 404 });
  });
  await page.goto("/home");
  await expect(page.getByRole("heading", { name: "Predict your next period" })).toBeVisible();
  await page.getByLabel("First start date").fill("2025-01-01");
  await page.getByLabel("Second start date").fill("2025-01-29");
  await page.getByLabel("Third start date").fill("2025-02-26");
  await page.getByRole("button", { name: "Calculate next period" }).click();
  await expect(page.getByRole("heading", { name: "Estimated next start" })).toBeVisible();
  await expect(page.getByText("March 26, 2025", { exact: true })).toBeVisible();
  expect(requests.length).toBeGreaterThan(0);
  expect(requests.every((request) => request.endsWith("/api/v1/auth/session "))).toBe(true);
  expect(await page.evaluate(() => [localStorage.length, sessionStorage.length])).toEqual([0, 0]);
  await page.reload();
  await expect(page.getByLabel("First start date")).toHaveValue("");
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
