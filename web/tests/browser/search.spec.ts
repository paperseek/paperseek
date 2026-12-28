import { expect, test } from "@playwright/test";
import { createState, ids, requestsTo } from "./mock-backend";
import { noHorizontalOverflow, open } from "./workspace-helpers";

test("new search defaults come from settings and submit names saved connections only", async ({ page }) => {
  const state = await open(page, "/search");
  await expect(page.getByRole("combobox", { name: "数据源" })).toContainText("OpenAlex");
  await expect(page.getByRole("combobox", { name: "检索预算" })).toContainText("自动");
  await page.getByLabel("研究问题").fill("LLM screening");
  await page.getByRole("button", { name: "开始检索" }).click();
  await expect(page).toHaveURL(/\/runs\/abababab/);
  const body = state.submissions[0];
  expect(body).toMatchObject({ question: "LLM screening", source: "openalex", search_budget: "fast", retrieval: { mode: "local_fusion" }, connections: { llm: ids.llm } });
  expect(body.credentials).toBeUndefined();
  expect(JSON.stringify(body)).not.toMatch(/api_key/);
});

test("only usable sources are offered and required-key sources stay hidden", async ({ page }) => {
  await open(page, "/search");
  await page.getByRole("combobox", { name: "数据源" }).click();
  await expect(page.getByRole("option")).toHaveText(["OpenAlex", "arXiv", "PubMed"]);
});

test("more options count changes, field dialog filters, and reset restores defaults", async ({ page }) => {
  await open(page, "/search");
  await page.getByText("更多选项").click();
  await page.getByTestId("field-selector-toggle").click();
  const dialog = page.getByRole("dialog", { name: "选择研究领域" });
  await dialog.getByRole("searchbox").fill("医学");
  await dialog.getByRole("checkbox", { name: "医学" }).check({ force: true });
  await dialog.getByRole("button", { name: "完成" }).click();
  await expect(page.getByTestId("field-selector-summary")).toHaveText("医学");
  await page.getByRole("switch", { name: "引用扩展" }).uncheck({ force: true });
  await expect(page.getByText("2 项已修改")).toBeVisible();
  await page.getByRole("button", { name: "恢复默认" }).click();
  await expect(page.getByTestId("field-selector-summary")).toHaveText("不限");
  await expect(page.getByRole("switch", { name: "引用扩展" })).toBeChecked();
});

test("unconfigured pre-ranking modes are disabled with a configure entry", async ({ page }) => {
  await open(page, "/search");
  await page.getByText("更多选项").click();
  await page.getByRole("combobox", { name: "候选初排序" }).click();
  await expect(page.getByRole("option", { name: /Embedding \+ Rerank/ })).toHaveAttribute("aria-disabled", "true");
  await expect(page.getByRole("link", { name: "去配置" })).toBeVisible();
});

test("first run without an LLM connection shows setup steps and blocks submission", async ({ page }) => {
  const state = createState();
  state.connections = [];
  state.defaults.search_llm = "";
  await open(page, "/search", state);
  const setup = page.getByRole("region", { name: "开始前，先连接一个模型" });
  await expect(setup).toBeVisible();
  // Source keys are an optional step to configure, not something already done.
  await expect(setup.locator(".step-dot.done")).toHaveCount(0);
  await expect(setup).toContainText("数据源密钥 · 可选");
  await expect(setup.getByRole("link", { name: "配置" }).first()).toHaveAttribute("href", "/settings/sources");
  await page.getByLabel("研究问题").fill("question");
  await expect(page.getByRole("button", { name: "开始检索" })).toBeDisabled();
  await page.getByRole("link", { name: "添加连接" }).click();
  await expect(page.getByRole("dialog", { name: "添加连接" })).toBeVisible();
});

test("a running search does not block the next one; Ctrl+Enter submits", async ({ page }) => {
  const state = createState();
  state.runs[ids.running] = { ...state.runs[ids.done], id: ids.running, question: "Running search", status: "running", result_count: 0 };
  await open(page, "/search", state);
  await page.getByLabel("研究问题").fill("next question");
  await expect(page.getByText("已有检索正在运行")).toHaveCount(0);
  await expect(page.getByRole("button", { name: "开始检索" })).toBeEnabled();
  await page.getByLabel("研究问题").press("Control+Enter");
  await expect(page).toHaveURL(/\/runs\/abababab/);
});

test("search uses a visible upload box, supports drops and replacement on narrow screens", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await open(page, "/search");
  const zone = page.getByTestId("search-attachment-btn");
  await expect(zone).toContainText("上传参考附件");
  await expect(zone).toHaveCSS("border-top-style", "dashed");
  await expect(zone).toContainText("10 MB");
  const input = page.getByLabel("研究问题");
  await input.fill("研究问题保留");
  const question = await input.boundingBox();
  const box = await zone.boundingBox();
  expect(box!.y).toBeGreaterThan(question!.y + question!.height);
  expect(box!.width).toBeCloseTo(question!.width, 0);
  const file = await page.evaluateHandle(() => {
    const transfer = new DataTransfer();
    transfer.items.add(new File(["example"], "很长的附件名".repeat(16) + ".txt", { type: "text/plain" }));
    return transfer;
  });
  await zone.dispatchEvent("dragover", { dataTransfer: file });
  await expect(zone).toHaveClass(/active/);
  await zone.dispatchEvent("drop", { dataTransfer: file });
  await file.dispose();
  await expect(page.getByTestId("search-attachment-name")).toContainText("很长的附件名");
  expect(await noHorizontalOverflow(page)).toBe(true);
  const choose = page.waitForEvent("filechooser");
  await page.getByRole("button", { name: "更换附件" }).click();
  await (await choose).setFiles({ name: "proposal.pdf", mimeType: "application/pdf", buffer: Buffer.from("pdf") });
  await expect(page.getByTestId("search-attachment-name")).toHaveText("proposal.pdf");
  await page.getByTestId("search-attachment-remove").click();
  await expect(zone).toBeVisible();
  await expect(input).toHaveValue("研究问题保留");
  await zone.focus();
  const keyboardChoose = page.waitForEvent("filechooser");
  await zone.press("Enter");
  await (await keyboardChoose).setFiles([]);
});

test("reference attachment parses, previews, reports format errors, and forwards context to intent recognition", async ({ page }) => {
  const state = await open(page, "/search");

  // Unsupported Office/binary error surfaces cleanly without blocking subsequent upload
  await page.getByTestId("search-attachment-input").setInputFiles({
    name: "slides.ppt",
    mimeType: "application/vnd.ms-powerpoint",
    buffer: Buffer.from("legacy-slides"),
  });
  await expect(page.getByTestId("search-attachment-error")).toContainText("LibreOffice");

  // Valid PDF attachment parses and shows metadata + preview
  await page.getByTestId("search-attachment-input").setInputFiles({
    name: "proposal.pdf",
    mimeType: "application/pdf",
    buffer: Buffer.from("%PDF-1.4 sample proposal"),
  });
  await expect(page.getByTestId("search-attachment-error")).toHaveCount(0);
  const chip = page.getByTestId("search-attachment-chip");
  await expect(chip).toBeVisible();
  await expect(page.getByTestId("search-attachment-name")).toHaveText("proposal.pdf");
  await expect(chip).toContainText("前 4/6 页");

  // Question remains required even when an attachment is ready
  await expect(page.getByRole("button", { name: "开始检索" })).toBeDisabled();

  await page.getByTestId("search-attachment-preview-toggle").click();
  await expect(page.getByTestId("search-attachment-preview")).toContainText("Contrastive Graph Representation Learning");

  await page.getByLabel("研究问题").fill("查找与附件框架相关的分子性质预测文献");
  await page.getByRole("button", { name: "开始检索" }).click();
  await expect(page).toHaveURL(/\/runs\/abababab/);

  expect(state.submissions[0]).toMatchObject({
    question: "查找与附件框架相关的分子性质预测文献",
    reference_filename: "proposal.pdf",
    reference_context: "Extracted PDF proposal: Contrastive Graph Representation Learning.",
  });
  await expect(requestsTo(state, "POST", "/runs/attachment")).toHaveLength(2);
});

test("a failed replacement clears the old attachment before submission", async ({ page }) => {
  const state = await open(page, "/search");
  const input = page.getByTestId("search-attachment-input");
  await input.setInputFiles({ name: "paper.pdf", mimeType: "application/pdf", buffer: Buffer.from("sample") });
  await expect(page.getByTestId("search-attachment-chip")).toBeVisible();
  await input.setInputFiles({ name: "slides.ppt", mimeType: "application/vnd.ms-powerpoint", buffer: Buffer.from("legacy") });
  await expect(page.getByTestId("search-attachment-error")).toBeVisible();
  await expect(page.getByTestId("search-attachment-chip")).toHaveCount(0);
  await page.getByLabel("研究问题").fill("单独检索论文");
  await page.getByRole("button", { name: "开始检索" }).click();
  await expect(page).toHaveURL(/\/runs\/abababab/);
  expect(state.submissions[0]).not.toHaveProperty("reference_context");
});

test("unpaginated Word text is ready without opening the preview or confirming", async ({ page }) => {
  const state = await open(page, "/search");
  await page.route("**/runs/attachment?*", route => route.fulfill({ json: {
    filename: "study.docx", format: "docx", text: "Methods", truncated: true,
    warnings: ["layout_unavailable", "partial_page_errors"], char_count: 7,
  } }));
  await page.getByLabel("研究问题").fill("查找相关论文");
  await page.getByTestId("search-attachment-input").setInputFiles({
    name: "study.docx", mimeType: "application/octet-stream", buffer: Buffer.from("study"),
  });
  const chip = page.getByTestId("search-attachment-chip");
  await expect(chip).toContainText("部分页面读取失败");
  await expect(chip).not.toContainText("原文分页");
  await expect(chip.getByRole("checkbox")).toHaveCount(0);
  await expect(page.getByTestId("search-attachment-preview")).toHaveCount(0);
  await expect(page.getByTestId("search-attachment-preview-toggle")).toBeVisible();
  await page.getByRole("button", { name: "开始检索" }).click();
  await expect(page).toHaveURL(/\/runs\/abababab/);
  expect(state.submissions[0]).toMatchObject({ reference_context: "Methods", reference_filename: "study.docx" });
});
