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
