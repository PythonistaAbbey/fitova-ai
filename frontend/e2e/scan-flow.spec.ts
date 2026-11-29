import { expect, test } from "@playwright/test";

test("home page shows the FITOVA brand and honest status", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByRole("heading", { level: 1 })).toContainText("Perfect fit.");
  await expect(page.getByText("Measurements will be released per measurement only after")).toBeVisible();
});

test("consent, calibration and on-device guidance with an empty room", async ({ page }) => {
  await page.goto("/scan/new");
  const agree = page.getByRole("button", { name: "I agree, continue" });
  await expect(page.getByText("never used to train AI models")).toBeVisible();
  await expect(agree).toBeDisabled();
  await page.getByLabel("I am 18 or older.").check();
  await page.getByLabel(/I agree to FITOVA processing/).check();
  await agree.click();

  await expect(page.getByRole("heading", { name: "Get ready" })).toBeVisible();
  await expect(page.getByText("hijab or headscarf is welcome")).toBeVisible();
  await page.getByText("Bust-based").click();
  await page.getByRole("button", { name: "Continue" }).click();

  await expect(page.getByRole("heading", { name: "Calibration" })).toBeVisible();
  const cont = page.getByRole("button", { name: "Continue" });
  await page.getByLabel("Barefoot height").fill("50");
  await expect(cont).toBeDisabled();
  await page.getByLabel("Barefoot height").fill("172.5");
  await cont.click();

  // MediaPipe runs in the browser on the fake camera (no person in frame).
  await expect(page.getByText("Step into the frame so your whole body is visible.")).toBeVisible({ timeout: 45_000 });
  await expect(page.getByRole("img", { name: "0 of 8 viewing angles captured" })).toBeVisible();
});
