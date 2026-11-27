import { expect, test } from "@playwright/test";
test("evidence, waveform, calculator, fault, and download", async ({
  page,
}) => {
  await page.goto("./");
  await expect(
    page.getByRole("heading", { name: "Power supply diagnostics" }),
  ).toBeVisible();
  await expect(page.getByText("BEHAVIOURAL SIMULATION").first()).toBeVisible();
  await page.getByRole("link", { name: "Oscilloscope", exact: true }).click();
  await page.getByLabel("Simulation scenario").selectOption("load-step");
  await expect(page.locator(".recharts-line-curve").first()).toBeVisible();
  await page.getByLabel("Timebase").selectOption("ripple");
  await expect(page.getByText("Viewport peak-to-peak")).toBeVisible();
  await page.getByRole("link", { name: "Calculator" }).click();
  await page.getByLabel("Input voltage (V)").fill("0");
  await expect(page.getByRole("alert")).toBeVisible();
  await page.getByRole("link", { name: "Fault lab" }).click();
  await page.getByLabel("Replay case").selectOption("overload");
  await expect(page.getByText("20 ms")).toBeVisible();
  await page.getByRole("link", { name: "Verification" }).click();
  await expect(page.getByText("PWR-03")).toBeVisible();
  const href = await page
    .getByRole("link", { name: "Evidence manifest" })
    .getAttribute("href");
  expect((await page.request.get(href!)).ok()).toBeTruthy();
});
test("mobile navigation and usable viewport", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("./#circuit");
  await page.getByRole("button", { name: /2.*Buck converter/ }).click();
  await expect(
    page.getByRole("heading", { name: "Buck converter" }),
  ).toBeVisible();
  await page.getByRole("link", { name: "Support" }).click();
  await expect(
    page.getByRole("heading", { name: "Engineering support" }),
  ).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(
    390,
  );
});

test("support downloads resolve", async ({ page }) => {
  await page.goto("./#support");
  const links = page.getByRole("link", { name: "Open document" });
  await expect(links).toHaveCount(6);
  for (const link of await links.all()) {
    const url = new URL((await link.getAttribute("href"))!, page.url());
    const response = await page.request.get(url.href);
    expect(response.ok(), url.href).toBeTruthy();
    expect(await response.body()).not.toHaveLength(0);
  }
});
