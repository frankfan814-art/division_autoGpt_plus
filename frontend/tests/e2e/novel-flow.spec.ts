import { test, expect } from "@playwright/test";

test("novel flow: login -> create project -> view chapters", async ({ page }) => {
  await page.goto("/login");

  await page.getByPlaceholder("邮箱或用户名").fill("demo@example.com");
  await page.getByPlaceholder("••••••••").fill("password123");
  await page.getByRole("button", { name: "登录" }).click();

  await page.goto("/");
  await page.getByRole("link", { name: "新建项目" }).click();

  await expect(page).toHaveURL(/\/projects\/new/);
  await page.waitForFunction(() => {
    const input = document.querySelector(
      "input[placeholder='例如：万古第一仙']",
    ) as HTMLInputElement | null;
    if (!input) return false;
    return Object.keys(input).some((key) => key.startsWith("__reactProps$"));
  });

  const nameInput = page.getByPlaceholder("例如：万古第一仙");
  await nameInput.fill("二十章流程验证");
  await expect(nameInput).toHaveValue("二十章流程验证");
  await page.getByRole("button", { name: "玄幻" }).click();

  await expect(page.getByPlaceholder("例如：万古第一仙")).toHaveValue("二十章流程验证");

  const chaptersInput = page
    .locator("label:has-text('目标章节数')")
    .locator("..")
    .locator("input");
  await chaptersInput.fill("20");

  const createButton = page.getByRole("button", { name: "创建项目" });
  await expect(createButton).toBeEnabled();
  await createButton.click();

  await page.goto("/projects/preview-20");
  await page.getByRole("link", { name: "章节" }).click();
  await expect(page).toHaveURL(/\/chapters/);
  await expect(page.getByRole("heading", { name: "章节管理" })).toBeVisible();
});
