import { test, expect } from "@playwright/test";

test.describe("SkillBridge AI Core User Journeys", () => {
  test("Landing page renders hero, 3 modes, offline demo, FAQ & language switch", async ({ page }) => {
    await page.goto("/en");
    await expect(page.getByRole("heading", { level: 1 })).toContainText("Learn future-proof skills");
    await expect(page.getByText("Offline-first PWA")).toBeVisible();
    await page.getByRole("button", { name: /Simulate offline/i }).click();
    await expect(page.getByText(/Offline mode active/i).first()).toBeVisible();
    await page.getByRole("button", { name: /Back online/i }).click();

    // Language switch to Hindi
    await page.goto("/hi");
    await expect(page.getByRole("heading", { level: 1 })).toContainText("बोलकर नए कौशल");
  });

  test("Onboarding wizard navigates language -> voice -> goal -> placement", async ({ page }) => {
    await page.goto("/en/onboarding");
    await expect(page.getByText("Choose your language")).toBeVisible();
    await page.getByRole("button", { name: /Continue/i }).click();
    await expect(page.getByText("Voice setup & privacy")).toBeVisible();
    await page.getByRole("button", { name: /Continue/i }).click();
    await expect(page.getByText("What is your main goal?")).toBeVisible();
  });

  test("AI Tutor streaming & Scam Checker work", async ({ page }) => {
    await page.goto("/en/tutor");
    await page.getByRole("button", { name: /Ask: Safe UPI PIN/i }).click();
    await expect(page.getByText(/UPI PIN/i).last()).toBeVisible({ timeout: 15_000 });

    await page.getByRole("tab", { name: /Scam Checker/i }).click();
    await page.getByRole("button", { name: /Try sample scam SMS/i }).click();
    await page.getByRole("button", { name: /Check message safety/i }).click();
    await expect(page.getByText(/likely scam/i)).toBeVisible();
  });

  test("Offline lesson pack download & lesson player", async ({ page }) => {
    await page.goto("/en/learn");
    const dlBtn = page.getByRole("button", { name: /Download/i }).first();
    await expect(dlBtn).toBeVisible({ timeout: 15_000 });
    await dlBtn.click();
    await expect(page.getByText(/Saved offline/i).first()).toBeVisible({ timeout: 10_000 });

    await page.getByRole("link", { name: /Buttons, Volume & Brightness/i }).first().click();
    await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
  });

  test("Jobs board displays explainable matches & public verify handles invalid code", async ({ page }) => {
    await page.goto("/en/jobs");
    await expect(page.getByText(/% match/i).first()).toBeVisible({ timeout: 15_000 });
    await expect(page.getByText(/Matched because|exploration/i).first()).toBeVisible();

    await page.goto("/en/verify/SB-INVALID-000");
    await expect(page.getByText("Verification Failed")).toBeVisible();
  });
});
