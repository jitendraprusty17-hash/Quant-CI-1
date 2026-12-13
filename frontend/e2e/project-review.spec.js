import { test, expect } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";
import { readFile } from "node:fs/promises";

const source = `from sklearn.ensemble import RandomForestClassifier as Forest
api_key = "fixture-secret-never-display"
model = Forest()
model.fit(X_train, y_train)
`;

test("presentation example produces a real API review and clears after failed replacement", async ({
  page,
}) => {
  await page.goto("/app/projects");
  await page.getByRole("button", { name: "Try example analysis" }).click();
  await expect(page.locator(".report-source")).toContainText("demo_model.py");
  await page.getByRole("tab", { name: "Models & applications" }).click();
  await expect(
    page.getByRole("heading", { name: "LogisticRegression", exact: true }),
  ).toBeVisible();
  await page
    .getByLabel("Public GitHub URL")
    .fill("https://example.com/invalid");
  await page
    .getByRole("button", { name: "Inspect repository", exact: true })
    .click();
  await expect(page.getByRole("alert")).toBeVisible();
  await expect(page.locator(".project-report")).toHaveCount(0);
});

test("explicit example optimization uses the API and clears when returning to manual", async ({
  page,
}) => {
  await page.goto("/app/optimize");
  await page
    .getByRole("button", { name: "Example inputs", exact: true })
    .click();
  const demoNotice = page
    .getByRole("status")
    .filter({ hasText: "Demo inputs" });
  await expect(demoNotice).toContainText("synthetic risk scores");
  await page
    .getByRole("button", { name: "Run optimization", exact: true })
    .click();
  const sequence = page.getByRole("region", {
    name: "Your selected test sequence",
  });
  await expect(sequence).toContainText("demo/test_login");
  await expect(sequence).toContainText("demo/test_profile");
  await expect(sequence).not.toContainText("demo/test_checkout");
  await page.getByRole("button", { name: "Manual tests", exact: true }).click();
  await expect(demoNotice).toHaveCount(0);
  await expect(sequence).toHaveCount(0);
  await expect(
    page.getByRole("button", { name: "Run optimization", exact: true }),
  ).toBeDisabled();
});

test("ZIP project and notebook uploads use the same review flow", async ({
  page,
}) => {
  await page.goto("/app/projects");
  const archive =
    "UEsDBBQAAAAIAI92gV0rZfErMAAAADcAAAAIAAAAbW9kZWwucHlLK8rPVSjOzklNLMrTy8nMS00sis/NT0nNUcjMLcgvKlEIykxJT+WCCNlCeBqaXABQSwMEFAAAAAgAkHaBXYunJcgbAAAAGQAAAA0AAAB0ZXN0X21vZGVsLnB5S0lNUyhJLS6JLyhKTclMLtHQtFIoSCwu5gIAUEsBAhQAFAAAAAgAj3aBXStl8SswAAAANwAAAAgAAAAAAAAAAAAAAIABAAAAAG1vZGVsLnB5UEsBAhQAFAAAAAgAkHaBXYunJcgbAAAAGQAAAA0AAAAAAAAAAAAAAIABVgAAAHRlc3RfbW9kZWwucHlQSwUGAAAAAAIAAgBxAAAAnAAAAAAA";
  await page.getByLabel("Project ZIP, Python file, or notebook").setInputFiles({
    name: "project.zip",
    mimeType: "application/zip",
    buffer: Buffer.from(archive, "base64"),
  });
  await page
    .getByRole("button", { name: "Analyze files", exact: true })
    .click();
  await expect(page.locator(".report-source")).toContainText("project.zip");
  await page.getByRole("tab", { name: "Models & applications" }).click();
  await expect(
    page.getByRole("heading", { name: "Ridge", exact: true }),
  ).toBeVisible();
  await page.getByRole("tab", { name: "Test sequence" }).click();
  await expect(page.locator(".test-plan")).toContainText(
    "test_model.py::test_predict",
  );
  const notebook = {
    cells: [
      { cell_type: "code", source: "from sklearn.cluster import KMeans" },
      { cell_type: "code", source: "model = KMeans()" },
    ],
  };
  await page.getByLabel("Project ZIP, Python file, or notebook").setInputFiles({
    name: "model.ipynb",
    mimeType: "application/json",
    buffer: Buffer.from(JSON.stringify(notebook)),
  });
  await page
    .getByRole("button", { name: "Analyze files", exact: true })
    .click();
  await expect(page.locator(".report-source")).toContainText("model.ipynb");
  await page.getByRole("tab", { name: "Models & applications" }).click();
  await expect(
    page.getByRole("heading", { name: "KMeans", exact: true }),
  ).toBeVisible();
  await expect(page.locator(".model-item")).toContainText("model.ipynb#cell-2");
});

test("source upload produces evidence, model guidance and a verified ordered budget", async ({
  page,
}) => {
  const errors = [];
  page.on("pageerror", (error) => errors.push(error.message));
  await page.goto("/app/projects");
  await page.getByLabel("Project ZIP, Python file, or notebook").setInputFiles({
    name: "model.py",
    mimeType: "text/plain",
    buffer: Buffer.from(source),
  });
  await page
    .getByRole("button", { name: "Analyze files", exact: true })
    .click();
  await expect(
    page.getByRole("heading", { name: "Evidence first. Next steps clear." }),
  ).toBeVisible();
  await expect(page.locator(".safety-verdict strong")).toHaveText(
    "Review required",
  );
  await expect(page.locator(".findings-list")).toContainText("credential-like");
  await expect(page.locator("body")).not.toContainText(
    "fixture-secret-never-display",
  );
  await expect(page.locator(".findings-list")).toContainText("model.py:2");
  expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([]);

  await page.getByRole("tab", { name: "Risks & errors" }).focus();
  await page.keyboard.press("ArrowRight");
  await expect(
    page.getByRole("tab", { name: "Models & applications" }),
  ).toBeFocused();
  await expect(
    page.getByRole("heading", { name: "RandomForestClassifier" }),
  ).toBeVisible();
  await page.getByText("Recommended model tests", { exact: true }).click();
  await expect(page.locator(".model-item")).toContainText("Macro F1");
  await expect(page.locator(".model-item")).toContainText("model.py:3");

  await page.getByRole("tab", { name: "Test sequence" }).click();
  await expect(page.locator(".test-plan > li")).toHaveCount(9);
  await expect(page.locator(".test-plan h4").first()).toHaveText(
    "Source and configuration checks",
  );
  await expect(page.locator(".test-plan h4").nth(1)).toHaveText(
    "Artifact and input safety",
  );
  await page.getByLabel("Estimated seconds", { exact: true }).nth(0).fill("10");
  await page.getByLabel("Estimated seconds", { exact: true }).nth(1).fill("20");
  await page.getByLabel("Available seconds").fill("25");
  await expect(page.getByRole("status")).toContainText("Changes not applied");
  await page.getByRole("button", { name: "Apply budget" }).click();
  await expect(page.locator(".budget-explanation > strong")).toHaveText(
    "1 checks scheduled · 10 / 25 s",
  );
  await expect(page.locator(".plan-status").first()).toHaveText("scheduled");
  await expect(page.locator(".plan-status").nth(1)).toHaveText(
    "deferred by budget",
  );
  await expect(page.locator(".budget-dirty")).toHaveCount(0);
  await page.getByLabel("Available seconds").fill("30");
  await page.getByRole("button", { name: "Apply budget" }).click();
  await expect(page.locator(".budget-explanation > strong")).toHaveText(
    "2 checks scheduled · 30 / 30 s",
  );
  await page
    .getByText("Instructions & acceptance criteria", { exact: true })
    .first()
    .click();
  await expect(page.locator(".test-plan > li").first()).toContainText(
    "Pass condition",
  );
  expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([]);
  await page.screenshot({
    path: "test-results/project-review-desktop.png",
    fullPage: true,
  });
  await page.locator("#report-heading").click();
  await page.evaluate(() =>
    window.scrollTo({
      top: document.querySelector(".project-report").offsetTop - 24,
      behavior: "instant",
    }),
  );
  await page.screenshot({ path: "test-results/project-review-preview.png" });
  for (const width of [320, 768, 1024]) {
    await page.setViewportSize({ width, height: 900 });
    expect(
      await page.evaluate(
        () => document.documentElement.scrollWidth <= window.innerWidth,
      ),
    ).toBe(true);
  }
  await page.setViewportSize({ width: 320, height: 900 });
  expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([]);
  await page.screenshot({
    path: "test-results/project-review-mobile.png",
    fullPage: true,
  });

  const downloading = page.waitForEvent("download");
  await page.getByRole("button", { name: "Export report" }).click();
  const download = await downloading;
  const exported = JSON.parse(await readFile(await download.path(), "utf8"));
  expect(exported.budget.scheduled_seconds).toBe(30);
  expect(exported.models[0].task).toBe("classification");
  expect(JSON.stringify(exported)).not.toContain("access_token");
  expect(JSON.stringify(exported)).not.toContain(
    "fixture-secret-never-display",
  );
  await page.getByRole("button", { name: "Open workspace navigation" }).click();
  await page
    .getByRole("navigation", {
      name: "Mobile workspace navigation",
      exact: true,
    })
    .getByRole("link", { name: "Overview", exact: true })
    .click();
  await page.getByRole("button", { name: "Open workspace navigation" }).click();
  await page
    .getByRole("navigation", {
      name: "Mobile workspace navigation",
      exact: true,
    })
    .getByRole("link", { name: "Source Review", exact: true })
    .click();
  await expect(page.locator(".budget-explanation > strong")).toHaveText(
    "2 checks scheduled · 30 / 30 s",
  );
  expect(errors).toEqual([]);
});

test("malformed source yields a confirmed error rather than a safety pass", async ({
  page,
}) => {
  await page.goto("/app/projects");
  await page.getByLabel("Project ZIP, Python file, or notebook").setInputFiles({
    name: "broken.py",
    mimeType: "text/plain",
    buffer: Buffer.from("def broken(:\n"),
  });
  await page
    .getByRole("button", { name: "Analyze files", exact: true })
    .click();
  await expect(
    page.getByText("Confirmed source error", { exact: true }),
  ).toBeVisible();
  await expect(page.locator(".safety-verdict strong")).toHaveText(
    "Review required",
  );
  await expect(page.locator(".findings-list")).toContainText("broken.py:1");
});
