import { expect, test } from "@playwright/test";
import { execFileSync } from "node:child_process";
import { randomUUID } from "node:crypto";
import { readFile } from "node:fs/promises";
import type { Page } from "@playwright/test";

test.skip(!process.env.SPOT_ON_TEST_DATABASE_URL, "Requires the disposable test database.");

async function startDemo(page: Page) {
  await page.goto("/");
  await page.getByRole("button", { name: "Try synthetic demo" }).click();
  await expect(page.getByRole("heading", { name: "Your cycle at a glance" })).toBeVisible();
  await expect(page.getByText("Synthetic demo", { exact: true })).toBeVisible();
}

test("tracks, edits, checks safety, sets reminders, exports and deletes", async ({ page }) => {
  await startDemo(page);
  await page.getByRole("link", { name: "Log", exact: true }).click();
  await page.getByRole("link", { name: "Period", exact: true }).click();
  await page.getByRole("button", { name: "Save period" }).click();
  await expect(page.getByRole("heading", { name: "Period saved" })).toBeVisible();
  await expect(page.getByRole("heading", { name: "Recorded periods" })).toBeVisible();
  await expect(page.getByRole("link", { name: "Record end date" })).toBeVisible();
  await page.getByRole("link", { name: "View calendar" }).click();
  await expect(page.getByRole("table", { name: "Cycle calendar" })).toBeVisible();
  await page.getByRole("link", { name: "Edit", exact: true }).first().click();
  await expect(page.getByRole("heading", { name: "Edit period" })).toBeVisible();
  const date = await page.locator("input[name=start_date]").inputValue();
  await page.locator("input[name=end_date]").fill(date);
  await page.getByRole("button", { name: "Save period" }).click();
  await expect(page.getByRole("heading", { name: "Period saved" })).toBeVisible();

  await page.getByRole("link", { name: "Daily check-in", exact: true }).click();
  await page.getByRole("checkbox", { name: "Cramps", exact: true }).check();
  await page.getByRole("spinbutton", { name: "Cramps severity" }).fill("3");
  await page.getByLabel("Flow", { exact: true }).selectOption("spotting");
  await page.getByRole("button", { name: "Save check-in" }).click();
  await expect(page.getByText("Check-in saved.")).toBeVisible();
  await page.getByRole("link", { name: "View care" }).click();
  await expect(page.getByRole("heading", { name: "Try gentle warmth" })).toBeVisible();
  await page.getByRole("link", { name: "Log", exact: true }).click();
  await page.getByText("Any symptoms that need urgent attention?").click();
  await page.getByRole("checkbox", { name: "I feel faint or have fainted" }).check();
  await page.getByRole("button", { name: "Save check-in" }).click();
  await expect(page.getByRole("heading", { name: "Get emergency help" })).toBeVisible();
  await page.getByRole("link", { name: "View care" }).click();
  await expect(page.getByRole("heading", { name: "Get emergency help" })).toBeVisible();
  await expect(page.getByRole("heading", { name: "Try gentle warmth" })).toHaveCount(0);

  await page.getByRole("link", { name: "Settings", exact: true }).first().click();
  await page.getByRole("checkbox", { name: "Enable reminders", exact: true }).check();
  await page.getByRole("checkbox", { name: "3 days before" }).check();
  await page.getByRole("button", { name: "Save preferences" }).click();
  await expect(page.getByText("Preferences saved.")).toBeVisible();
  await page.getByRole("link", { name: "Privacy", exact: true }).click();
  const downloaded = page.waitForEvent("download");
  await page.getByRole("button", { name: "Export data" }).click();
  const output = JSON.parse(await readFile(await (await downloaded).path(), "utf-8"));
  expect(output.account.demo).toBe(true);
  expect(output.periods).toHaveLength(8);
  expect(output.checkins.some((row: { flow: string }) => row.flow === "spotting")).toBe(true);
  expect(output.preferences.reminder_offsets).toEqual([2, 3]);
  await page.getByRole("button", { name: "Delete account" }).click();
  await page.getByRole("textbox", { name: "Type DELETE DEMO to confirm" }).fill("DELETE DEMO");
  await page.getByRole("button", { name: "Confirm account deletion" }).click();
  await expect(page.getByRole("heading", { name: "Understand your cycle. Prepare for your needs." })).toBeVisible();
  await page.goto("/home");
  await expect(page.getByRole("heading", { name: "Sign in" })).toBeVisible();
});

test("registers, verifies fake mail and finishes onboarding", async ({ page }) => {
  const email = `browser-${randomUUID()}@example.com`;
  const password = "Unique synthetic password";
  await page.goto("/register");
  await page.getByLabel("Email address").fill(email);
  await page.getByLabel("Password", { exact: true }).fill(password);
  await page.getByRole("button", { name: "Create account" }).click();
  await expect(page.getByRole("heading", { name: "Verify your email" })).toBeVisible();
  const message = execFileSync("uv", ["run", "--locked", "python", "-m", "app.workers.mailbox", email], {
    cwd: "../backend", encoding: "utf-8",
    env: { ...process.env, SPOT_ON_DATABASE_URL: process.env.SPOT_ON_TEST_DATABASE_URL, SPOT_ON_ENVIRONMENT: "test" },
  });
  const code = message.trim().split(/\r?\n/).at(1)!;
  await page.getByLabel("Verification code").fill(code);
  await page.getByLabel("Password", { exact: true }).fill(password);
  await page.getByRole("button", { name: "Verify email" }).click();
  await page.getByLabel("Email address").fill(email);
  await page.getByLabel("Password", { exact: true }).fill(password);
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page.getByRole("heading", { name: "Set up your journal" })).toBeVisible();
  await page.getByLabel("Timezone").fill("Asia/Kathmandu");
  await page.getByLabel("Usual cycle length").fill("29");
  for (const [index, days] of [68, 40, 12].entries()) {
    const date = new Date(Date.now() - days * 86_400_000).toISOString().slice(0, 10);
    await page.getByRole("group", { name: `Earlier period ${index + 1}` }).getByLabel("Start date").fill(date);
  }
  await page.getByLabel("I am 18 or older").check();
  await page.getByLabel("I agree to the local storage of my synthetic tracking data").check();
  await page.getByRole("button", { name: "Open journal" }).click();
  await expect(page.getByRole("heading", { name: "Your cycle at a glance" })).toBeVisible();
  await expect(page.getByText("Based on 2 logged cycle intervals. The window is a heuristic estimate.")).toBeVisible();
});
