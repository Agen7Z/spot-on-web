import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";

test("has no automatically detected WCAG A or AA violations on core screens", async ({ page }) => {
  test.skip(!process.env.SPOT_ON_TEST_DATABASE_URL, "Requires the disposable database.");
  await page.goto("/");
  const audit = async () => {
    const result = await new AxeBuilder({ page }).withTags([
      "wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa",
    ]).analyze();
    expect(result.violations.map((item) => ({ id: item.id, targets: item.nodes.map((node) => node.target) }))).toEqual([]);
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
  };
  await expect(page.getByRole("button", { name: "Try synthetic demo" })).toBeVisible();
  await audit();
  await page.getByRole("button", { name: "Try synthetic demo" }).click();
  await expect(page.getByRole("heading", { name: "Your cycle at a glance" })).toBeVisible();
  await audit();
  await page.getByRole("link", { name: "Calendar", exact: true }).click();
  await expect(page.getByRole("table", { name: "Cycle calendar" })).toBeVisible();
  await audit();
  await page.getByRole("link", { name: "Log", exact: true }).click();
  await expect(page.getByRole("button", { name: "Save check-in" })).toBeVisible();
  await audit();
});
