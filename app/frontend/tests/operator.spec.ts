import { test, expect } from "@playwright/test";
import { readFileSync } from "node:fs";
import path from "node:path";
const token = readFileSync(
  path.resolve("../outputs/local-access-token.txt"),
  "utf8",
).trim();
test("Operator journey: zone, approved policy, demo, action, analytics, export", async ({
  page,
}) => {
  await page.goto("/");
  await page.getByLabel("Local access token").fill(token);
  await page.getByRole("button", { name: "Connect to console" }).click();
  await expect(
    page.getByRole("heading", { name: "Overview", exact: true }),
  ).toBeVisible();
  await page.getByRole("button", { name: "Operations", exact: true }).click();
  await page.getByRole("button", { name: "Zones", exact: true }).click();
  await page.getByLabel("Zone name").fill("E2E test zone " + Date.now());
  await page.getByRole("button", { name: "Register zone", exact: true }).click();
  await expect(page.getByRole("status")).toContainText("Zone registered");
  await page.getByRole("button", { name: "Policies", exact: true }).click();
  await page.getByLabel("Fallback ε for unidentified or out-of-range groups (optional)").fill("1");
  await page.getByRole("button", { name: "Save draft for review" }).click();
  await page.getByRole("button", { name: "Approve this policy" }).last().click();
  await expect(
    page.getByText("APPROVED", { exact: true }).last(),
  ).toBeVisible();
  await page.getByRole("button", { name: "Setpoint recommendations", exact: true }).click();
  await page.getByLabel("Approved policy").selectOption({ index: 1 });
  await page.getByRole("button", { name: "Generate simulated data" }).click();
  await expect(page.getByRole("status")).toContainText("simulated observations");
  await page.getByRole("button", { name: "Calculate setpoint" }).click();
  await expect(
    page.getByRole("heading", { name: "Review recommendation · Pending action" }),
  ).toBeVisible();
  await page.getByLabel("Reason for action").fill("E2E simulated approval");
  await page.getByRole("button", { name: "Approve", exact: true }).click();
  await expect(page.getByRole("status")).toContainText("Saved action: Approve");
  await page.screenshot({
    path: "../validation/OPERATION.png",
    fullPage: true,
  });
  await page.getByRole("button", { name: "Analytics & admin", exact: true }).click();
  await page.getByRole("button", { name: "Run analysis" }).click();
  await expect(
    page.getByText("Asia/Seoul · DEMO", { exact: true }),
  ).toBeVisible();
  await page.getByRole("button", { name: "Elicitation", exact: true }).click();
  // The session default is unlimited. Exercise the optional five-minute clock.
  await expect(page.locator("#budget")).toHaveValue("0");
  await page.locator("#budget").selectOption("300");
  await page.clock.install();
  await page.getByRole("button", { name: "Create session" }).click();
  const clock = page.getByRole("timer", { name: "Survey time remaining" });
  await expect(clock).toContainText(/0[45]:\d{2}/);
  await page.clock.fastForward(2000);
  await expect(clock).not.toContainText("05:00");
  await expect(page.getByRole("button", { name: "View results" })).toBeVisible();
  await page.getByRole("button", { name: "View results" }).click();
  await expect(
    page.getByRole("heading", { name: "COMMON · Common ε benchmark" }),
  ).toBeVisible();
  const download = page.waitForEvent("download");
  await page.getByRole("button", { name: "Export records" }).click();
  expect((await download).suggestedFilename()).toMatch(/npsdm-.*zip/);
  await page.screenshot({
    path: "../validation/ELICITATION.png",
    fullPage: true,
  });
});
test("Invalid credentials remain blocked", async ({ page }) => {
  await page.goto("/");
  await page.getByLabel("Local access token").fill("invalid");
  await page.getByRole("button", { name: "Connect to console" }).click();
  await expect(page.locator(".error[role=alert]")).toContainText(
    "Valid bearer token required",
  );
});

test("Scenario-first question, utility drilldown and requested fonts", async ({
  page,
}) => {
  await page.goto("/");
  await page.getByLabel("Local access token").fill(token);
  await page.getByRole("button", { name: "Connect to console" }).click();
  await expect(
    page.getByRole("heading", {
      name: "Different preferences, one shared setpoint",
    }),
  ).toBeVisible();
  await page.screenshot({
    path: "../validation/OVERVIEW_V2.png",
    fullPage: true,
  });
  await page.getByRole("button", { name: "Try the first question without data" }).click();
  await expect(
    page.getByRole("heading", { name: "Choose a shared setpoint for 5 occupants" }),
  ).toBeVisible();
  await expect(
    page.getByText("Average deviation for 5 occupants", { exact: true }),
  ).toHaveCount(2);
  await expect(
    page.getByText("Maximum deviation", { exact: true }),
  ).toHaveCount(2);
  await expect(
    page.getByRole("heading", { name: "How evenly is utility distributed?" }),
  ).toHaveCount(0);
  await page.getByText("Compare individual utilities anonymously", { exact: true }).click();
  await expect(
    page.getByRole("heading", { name: "How evenly is utility distributed?" }),
  ).toBeVisible();
  await page.getByRole("button", { name: "Participant 1 details" }).click();
  await expect(page.locator("#person-detail")).toContainText("Sex");
  await expect(page.locator("#person-detail")).toContainText("Age at the time of the study");
  await expect(page.locator("#person-detail")).toContainText("Preferred temperature");
  await page.evaluate(() => document.fonts.ready);
  expect(
    await page.locator("body").evaluate((e) => getComputedStyle(e).fontFamily),
  ).toBe('"Times New Roman", serif');
  await page.screenshot({
    path: "../validation/QUESTION_V2.png",
    fullPage: true,
  });
  await page.getByRole("button", { name: "End session", exact: true }).click();
  await page.getByRole("button", { name: "Operations", exact: true }).click();
  await page
    .getByRole("button", { name: "Occupancy & preferences", exact: true })
    .click();
  await page
    .getByRole("button", { name: "Approve sample policy and run demo", exact: true })
    .click();
  await expect(
    page.getByText("Demo ready.", { exact: false }),
  ).toBeVisible();
  await expect(page.getByText("Simulated indoor temperature", { exact: true })).toBeVisible();
});

test.describe("Publication captures at 2x resolution", () => {
  test.use({ deviceScaleFactor: 2 });
  test("Publication panels preserve context, uncertainty and responsive layout", async ({
    page,
  }) => {
    await page.goto("/");
    await page.getByLabel("Local access token").fill(token);
    await page.getByRole("button", { name: "Connect to console" }).click();
    await page
      .getByRole("button", { name: "Try the first question without data" })
      .click();
    await page
      .getByRole("button", { name: "Focus on question figure", exact: true })
      .click();
    await expect(page.locator(".figure-focused")).toHaveCount(1);
    await page.evaluate(() => document.fonts.ready);
    await page
      .locator('[data-figure="Question"]')
      .screenshot({ path: "../validation/FIGURE_QUESTION.png" });
    await page.keyboard.press("Escape");
    await expect(page.locator(".figure-focused")).toHaveCount(0);
    await page.getByRole("button", { name: "View results", exact: true }).click();
    await expect(page.locator('[data-figure="Results"]')).toContainText(
      "Awaiting responses",
    );
    await page.locator(".choice button").first().click();
    await expect(page.locator('[data-figure="Results"]')).toContainText(
      "1 valid response",
    );
    await page
      .getByRole("button", { name: "Focus on results figure", exact: true })
      .click();
    await expect(page.locator('[data-figure="Results"]')).toContainText(
      "Bayesian credible set",
    );
    await expect(page.locator('[data-figure="Results"] svg')).toHaveAttribute(
      "aria-label",
      /q=ε/,
    );
    await page
      .locator('[data-figure="Results"]')
      .screenshot({ path: "../validation/FIGURE_RESULT.png" });
    await page.setViewportSize({ width: 390, height: 844 });
    expect(
      await page
        .locator('[data-figure="Results"]')
        .evaluate((e) => e.scrollWidth <= e.clientWidth),
    ).toBe(true);
    await page.keyboard.press("Escape");
    await page.getByRole("button", { name: "End session", exact: true }).click();
  });
});

test("Adaptive sessions have no default time limit", async ({ page }) => {
  await page.goto("/");
  await page.getByLabel("Local access token").fill(token);
  await page.getByRole("button", { name: "Connect to console" }).click();
  await page.getByRole("button", { name: "Elicitation", exact: true }).click();
  await expect(page.locator("#budget")).toHaveValue("0");
  await page.getByRole("button", { name: "Create session" }).click();
  const clock = page.getByRole("timer", { name: "Survey time remaining" });
  await expect(clock).toContainText("Unlimited");
  await page.getByRole("button", { name: "End session", exact: true }).click();
});
