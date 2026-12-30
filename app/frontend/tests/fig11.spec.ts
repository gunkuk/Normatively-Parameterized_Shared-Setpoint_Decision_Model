import { test, expect } from "@playwright/test";

test("Fig. 11 works before login and beyond two comparisons", async ({ page, context }) => {
  await page.goto("/");
  const popup = context.waitForEvent("page");
  await page.locator('a[href="/fig11.html"]').first().click();
  const demo = await popup;
  const option = (key: string) => demo.locator('[data-key="' + key + '"]');
  await expect(demo.locator("#preferences b")).toHaveCount(5);
  await expect(option("A")).toContainText("0.926");
  await expect(option("B")).toContainText("0.969");
  await option("A").click();
  await demo.locator("#next").click();
  await option("B").click();
  await demo.locator("#next").click();
  await expect(demo.locator("#policy")).toContainText("ε = 2");
  await expect(demo.locator("#setpoint")).toContainText("23.6");
  await expect(demo.locator("#rows tr")).toHaveCount(5);
  await expect(demo.locator("#bars")).toContainText("0.883");
  await expect(option("A")).toHaveAttribute("aria-pressed", "true");
  for (let n = 3; n <= 8; n++) {
    await demo.locator("#more").click();
    await expect(demo.locator("#progress")).toContainText(String(n));
    await expect(demo.locator("#adopt")).toBeDisabled();
    // A respondent following ε = 2 strictly prefers the higher harmonic mean.
    const preferences = (await demo.locator("#preferences b").allTextContents()).map(parseFloat);
    const score = (t: number) =>
      preferences.reduce((sum, x) => sum + 1 / Math.max(.001, 1 - Math.abs(x - t) / 6), 0);
    await option(score(22) < score(23) ? "A" : "B").click();
    await demo.locator("#next").click();
  }
  await demo.locator("#reset").click();
  await expect(demo.locator("#next")).toBeDisabled();
  await option("B").click();
  await demo.locator("#next").click();
  await option("A").click();
  await demo.locator("#next").click();
  await expect(demo.locator("#adopt")).toBeDisabled();
  await expect(demo.locator("#more")).toBeHidden();
});
