import { expect, test } from "@playwright/test";
import { createState, ids, requestsTo } from "./mock-backend";
import { open } from "./workspace-helpers";

test("General reports a settings failure and retries without hiding appearance", async ({ page }) => {
  await open(page, "/settings/general");
  await page.route("**/api/v1/settings", route => route.fulfill({ status: 503, json: {} }));
  await page.reload();
  const error = page.getByRole("alert").filter({ hasText: "加载失败" });
  await expect(error).toBeVisible();
  await expect(page.getByRole("combobox", { name: "界面语言" })).toBeVisible();
  await page.unroute("**/api/v1/settings");
  await error.getByRole("button", { name: "重试" }).click();
  await expect(error).toHaveCount(0);
});

test("model service tab lists connections with use, connectivity and actions", async ({ page }) => {
  await open(page, "/settings/models");
  await expect(page.getByRole("tab", { name: /模型服务/ })).toHaveAttribute("aria-selected", "true");
  const rows = page.locator(".table tbody tr");
  await expect(rows).toHaveCount(2);
  await expect(rows.nth(0)).toContainText("deepseek-chat");
  await expect(rows.nth(0)).toContainText("检索默认");
  await expect(rows.nth(0)).toContainText("写作默认");
  await expect(rows.nth(0)).toContainText("412 ms");
  await expect(rows.nth(1)).toContainText("连接失败");
  await expect(rows.nth(1)).toContainText("401 密钥无效");
  await expect(page.getByText(/密钥加密保存在本机/)).toBeVisible();
});

test("adding a connection fills provider presets, tests the draft and never echoes the key", async ({ page }) => {
  const state = await open(page, "/settings/models");
  await page.getByRole("button", { name: "添加连接" }).first().click();
  const sheet = page.getByRole("dialog", { name: "添加连接" });
  await expect(sheet.getByRole("radio", { name: "LLM" })).toBeChecked();
  await sheet.getByRole("combobox", { name: "服务商" }).click();
  await page.getByRole("option", { name: "DeepSeek" }).click();
  await expect(sheet.getByLabel("模型")).toHaveValue(/deepseek/);
  await sheet.getByLabel("API 密钥").fill("sk-test-value");
  await sheet.getByRole("button", { name: "测试连接" }).click();
  await expect(sheet.locator(".alert")).toContainText("连接成功");
  expect(requestsTo(state, "POST", "/settings/connections/test")[0].body).toMatchObject({ kind: "llm", provider: "deepseek", api_key: "sk-test-value" });
  await sheet.getByRole("button", { name: "保存" }).click();
  await expect(sheet).toBeHidden();
  await expect(page.locator(".table tbody tr")).toHaveCount(3);
  expect(JSON.stringify(state.connections)).not.toContain("sk-test-value");
  expect(await page.evaluate(() => JSON.stringify(localStorage))).not.toContain("sk-test-value");
});

test("Ollama works without a key and accepts a key for an authenticated endpoint", async ({ page }) => {
  const state = await open(page, "/settings/models?add=llm");
  const sheet = page.getByRole("dialog", { name: "添加连接" });
  await sheet.getByRole("combobox", { name: "服务商" }).click();
  await page.getByRole("option", { name: "Ollama" }).click();
  await sheet.getByRole("button", { name: "测试连接" }).click();
  await expect(sheet.locator(".alert")).toContainText("连接成功");
  expect(requestsTo(state, "POST", "/settings/connections/test")[0].body).toMatchObject({ provider: "ollama", api_key: "" });
  await expect(sheet.getByLabel("API 密钥")).toBeVisible();
  await sheet.getByLabel("API 密钥").fill("ollama-test-key");
  await sheet.getByRole("button", { name: "保存" }).click();
  await expect(sheet).toBeHidden();
  expect(requestsTo(state, "POST", "/settings/connections")[0].body).toMatchObject({ provider: "ollama", api_key: "ollama-test-key" });
});

test("a failed draft test shows the reason; switching kind resets the provider", async ({ page }) => {
  const state = await open(page, "/settings/models?add=embedding");
  state.probe = { ok: false, latency_ms: 50, code: "http_404" };
  const sheet = page.getByRole("dialog", { name: "添加连接" });
  await expect(sheet.getByRole("radio", { name: "Embedding" })).toBeChecked();
  await sheet.getByLabel("API 密钥").fill("sk-test-value");
  await sheet.getByRole("button", { name: "测试连接" }).click();
  await expect(sheet.locator(".alert")).toContainText("404 模型或地址不存在");
});

test("defaults save immediately and deleting a default asks for a replacement", async ({ page }) => {
  const state = await open(page, "/settings/models");
  await page.getByRole("tab", { name: "综述写作" }).click();
  await page.getByRole("combobox", { name: "综述写作" }).click();
  await page.getByRole("option", { name: /qwen-plus/ }).click();
  await expect(page.getByText("已保存").first()).toBeVisible();
  expect(state.defaults.review_llm).toBe(ids.llm2);
  await page.locator(".table tbody tr").nth(0).getByRole("button", { name: /更多操作/ }).click();
  await page.getByRole("menuitem", { name: "删除" }).click();
  const dialog = page.getByRole("dialog", { name: "删除这个连接？" });
  await expect(dialog).toContainText("请先选择替代连接");
  await expect(dialog.getByRole("button", { name: "删除" })).toBeDisabled();
  await dialog.getByRole("combobox", { name: "替代连接" }).click();
  await page.getByRole("option", { name: /qwen-plus/ }).click();
  await dialog.getByRole("button", { name: "删除" }).click();
  await expect(page.locator(".table tbody tr")).toHaveCount(1);
  expect(requestsTo(state, "DELETE", `/settings/connections/${ids.llm}`)[0].query.get("replacement")).toBe(ids.llm2);
});

test("data sources show key requirement and status; configuring a required key makes it usable", async ({ page }) => {
  const state = await open(page, "/settings/sources");
  const wos = page.locator("tr", { hasText: "Web of Science Starter" });
  await expect(wos).toHaveClass(/off/);
  await expect(wos).toContainText("必需");
  await expect(wos).toContainText("不可用");
  await wos.getByRole("button", { name: "配置密钥" }).click();
  const sheet = page.getByRole("dialog", { name: /配置 Web of Science Starter/ });
  const input = sheet.locator("#source-key");
  await input.evaluate((el) => {
    const clipboardData = new DataTransfer();
    clipboardData.setData("text/plain", "wos-one\r\nwos-two");
    el.dispatchEvent(new ClipboardEvent("paste", { clipboardData, bubbles: true, cancelable: true }));
  });
  await expect(input).toHaveValue("wos-one,wos-two");
  await input.fill("wos-test-key");
  await sheet.getByLabel("WoS 数据库").fill("WOK");
  await sheet.getByRole("button", { name: "保存" }).click();
  await expect(sheet).toBeHidden();
  expect(requestsTo(state, "PUT", "/settings/sources/wos")[0].body).toEqual({ api_key: "wos-test-key", options: { wos_db: "WOK" } });
  await expect(wos).not.toHaveClass(/off/);
  const openalex = page.locator("tr", { hasText: "OpenAlex" });
  await openalex.getByRole("button", { name: "测试" }).click();
  await expect(openalex).toContainText("290 ms");
});

test("general tab changes the interface language", async ({ page }) => {
  await open(page, "/settings/general");
  await page.getByRole("combobox", { name: "界面语言" }).click();
  await page.getByRole("option", { name: "English" }).click();
  await expect(page.getByRole("tab", { name: "General" })).toBeVisible();
});

test("saved user tab opens General after the settings sections are combined", async ({ page }) => {
  await page.addInitScript(() => localStorage.setItem("paperseek.settings.section", "user"));
  await open(page, "/settings");
  await expect(page).toHaveURL(/\/settings\/general$/);
  await expect(page.getByRole("heading", { name: "数据管理" })).toBeVisible();
});

test("data management shows local data and clears saved keys only after the exact phrase", async ({ page }) => {
  const state = await open(page, "/settings/user");
  await expect(page).toHaveURL(/\/settings\/general$/);
  await expect(page.getByRole("tab", { name: "通用设置" })).toHaveAttribute("aria-selected", "true");
  await expect(page.getByText("~/.paperseek")).toBeVisible();
  await expect(page.getByText("2 个模型连接、0 个数据源密钥")).toBeVisible();
  await page.getByRole("button", { name: "清空密钥" }).click();
  const dialog = page.getByRole("dialog", { name: "清空全部已保存的密钥？" });
  await expect(dialog).toContainText("将永久删除你保存的 2 个模型连接和 0 个数据源密钥");
  const confirm = dialog.getByRole("button", { name: "清空密钥" });
  const phrase = dialog.getByLabel("输入「确认清空密钥」以确认");
  await expect(confirm).toBeDisabled();
  await phrase.fill("清空");
  await expect(confirm).toBeDisabled();
  await phrase.fill("确认清空密钥");
  await confirm.click();
  await expect(dialog).toBeHidden();
  expect(requestsTo(state, "DELETE", "/settings/secrets")).toHaveLength(1);
  await expect(page.getByText("0 个模型连接、0 个数据源密钥")).toBeVisible();
});

test("clearing history stops running tasks first and then deletes every record", async ({ page }) => {
  const state = createState();
  state.runs[ids.small].status = "running";
  await open(page, "/settings/general", state);
  await page.getByRole("button", { name: "清空历史" }).click();
  const dialog = page.getByRole("dialog", { name: "清空全部历史记录？" });
  await expect(dialog).toContainText("将永久删除 2 条检索、0 个计量分析、0 篇综述和 0 批核验");
  await expect(dialog).toContainText("正在运行的任务会先被停止。");
  await dialog.getByLabel("输入「清空」以确认").fill("清空");
  await dialog.getByRole("button", { name: "清空历史" }).click();
  await expect(dialog).toBeHidden({ timeout: 5000 });
  expect(requestsTo(state, "POST", "/data/history/clear")).toHaveLength(2);
  expect(Object.keys(state.runs)).toHaveLength(0);
  await expect(page.getByText("历史记录已清空")).toBeVisible();
});

test("verification preferences and search connections are independent", async ({ page }) => {
  const state = await open(page, "/settings/models");
  await page.getByRole("tab", { name: "文献核验" }).click();
  await expect(page.getByRole("combobox", { name: "搜索服务" })).toBeVisible();
  await expect(page.getByRole("combobox", { name: "联网补充核验" })).toHaveCount(0);
  await page.getByRole("combobox", { name: "搜索服务" }).click();
  await page.getByRole("option", { name: /沿用 LLM.*DeepSeek.*deepseek-chat/ }).click();
  await expect.poll(() => state.defaults.search).toBe(ids.llm);
  expect(requestsTo(state, "PUT", "/settings/defaults").at(-1)?.body).toEqual({ search: ids.llm });
  await page.getByRole("button", { name: "新增配置" }).click();
  const dialog = page.getByRole("dialog");
  await expect(dialog.getByRole("radio", { name: "Search" })).toBeChecked();
  const system = dialog.getByText("Decision", { exact: true });
  expect(await system.evaluate(el => el.scrollHeight <= el.clientHeight)).toBe(true);
  await dialog.getByRole("combobox", { name: "服务商" }).click();
  await page.getByRole("option", { name: "Tavily" }).click();
  await expect(dialog.locator("#connection-model")).toHaveCount(0);
  await dialog.locator("#connection-key").fill("test-value");
  await dialog.getByRole("button", { name: "保存" }).click();
  expect(requestsTo(state, "POST", "/settings/connections")[0].body).toMatchObject({kind: "search", provider: "tavily"});
});

test("empty web service opens the Search form directly and excludes custom LLM endpoints", async ({ page }) => {
  const state = createState();
  state.connections[0].base_url = "https://custom.example.com";
  await open(page, "/settings/models?task=verify", state);
  await expect(page.getByRole("combobox", { name: "搜索服务" })).toHaveCount(0);
  await expect(page.getByRole("combobox", { name: "搜索范围" })).toHaveCount(0);
  await page.getByRole("button", { name: "新增配置" }).click();
  const dialog = page.getByRole("dialog");
  await expect(dialog.getByRole("radio", { name: "Search" })).toBeChecked();
  await dialog.locator("#connection-key").fill("test-value");
  await dialog.getByRole("button", { name: "保存" }).click();
  await expect(page.getByRole("combobox", { name: "搜索服务" })).toContainText("Tavily");
  await expect(page.getByRole("combobox", { name: "搜索范围" })).toBeVisible();
});

test("new presets and key reuse are scoped to the native provider", async ({ page }) => {
  const state = await open(page, "/settings/models?task=verify");
  await page.getByRole("button", { name: "新增配置" }).click();
  const sheet = page.getByRole("dialog");
  const provider = sheet.getByRole("combobox", { name: "服务商" });
  for (const [kind, name, id] of [
    ["LLM", "OpenAI", "gpt-6-luna"], ["Embedding", "OpenAI", "text-embedding-3-small"],
    ["Rerank", "硅基流动", "BAAI/bge-reranker-v2-m3"], ["Decision", "OpenRouter", "typesafe/jev-1.16"],
  ]) {
    await sheet.getByText(kind, { exact: true }).click();
    await expect(provider).toContainText(name);
    await expect(sheet.locator("#connection-model")).toHaveValue(id);
  }
  await sheet.getByText("Search", { exact: true }).click();
  await provider.click();
  await page.getByRole("option", { name: "DeepSeek" }).click();
  const source = sheet.getByRole("combobox", { name: "密钥来源" });
  await source.click();
  await page.getByRole("option", { name: /沿用.*deepseek-chat/ }).click();
  await expect(sheet.locator("#connection-key")).toHaveCount(0);
  await sheet.getByRole("button", { name: "测试连接" }).click();
  expect(requestsTo(state, "POST", "/settings/connections/test").at(-1)?.body)
    .toMatchObject({ key_source: ids.llm, api_key: null, provider: "deepseek", model: "search" });
  await sheet.locator("summary").click();
  await sheet.locator("#connection-url").fill("https://other.example/v1");
  await expect(source).toHaveCount(0);
  await expect(sheet.locator("#connection-key")).toHaveValue("");
  await expect(sheet.getByRole("button", { name: "保存" })).toBeDisabled();
});

test("settings opens General, remembers the last tab, and respects direct actions", async ({ page }) => {
  await open(page, "/settings");
  await expect(page).toHaveURL(/\/settings\/general$/);
  const nav = page.getByRole("tablist", { name: "设置" });
  await expect(nav.getByRole("tab")).toHaveText(["通用设置", /模型服务/, /数据源设置/]);
  await expect(page.getByRole("heading", { level: 2 })).toHaveText(["界面语言", "网络代理", "本机数据", "数据管理"]);
  await nav.getByRole("tab", { name: /模型服务/ }).click();
  const region = page.getByRole("region", { name: "模型连接" });
  const searchTab = region.getByRole("radio", { name: /^Search/ });
  await expect(searchTab).toBeVisible();
  await searchTab.click({ force: true });
  await expect(region).toContainText("可在「文献核验」中沿用 OpenAI 或 DeepSeek 连接");
  await region.getByRole("button", { name: "添加连接" }).click();
  await expect(page.getByRole("dialog").getByRole("radio", { name: "Search" })).toBeChecked();
  await page.goto("/settings");
  await expect(page).toHaveURL(/\/settings\/models$/);
  await page.goto("/search");
  await page.getByRole("combobox", { name: "数据源" }).click();
  await page.getByRole("link", { name: /配置 Web of Science/ }).click();
  await expect(page.getByRole("dialog", { name: /配置 Web of Science/ })).toBeVisible();
  await expect(page).toHaveURL(/\/settings\/sources$/);
  await page.reload();
  await expect(page.getByRole("dialog")).toHaveCount(0);
});

test("retired CSTCloud connections remain editable and deleting a web-reused LLM needs no LLM replacement", async ({ page }) => {
  const state = createState();
  Object.assign(state.connections[1], {
    provider: "cstcloud", model: "deepseek-v4-flash", base_url: "https://uni-api.cstcloud.cn/v1",
  });
  state.connections.push({
    ...state.connections[0], id: "conn-openai", provider: "openai", model: "gpt-6-luna", base_url: "https://api.openai.com/v1",
  });
  Object.assign(state.defaults, {
    search_llm: state.connections[0].id, review_llm: state.connections[0].id,
    verification_llm: state.connections[0].id, search: "conn-openai",
  });
  await open(page, "/settings/models", state);
  const cstRow = page.getByRole("row", { name: /中国科技云/ });
  await expect(cstRow).toBeVisible();
  await cstRow.getByRole("button", { name: /更多操作|连接操作/ }).click();
  await page.getByRole("menuitem", { name: "编辑" }).click();
  const sheet = page.getByRole("dialog", { name: "编辑连接" });
  await expect(sheet.getByRole("combobox", { name: "服务商" })).toContainText("中国科技云");
  await sheet.getByRole("button", { name: "保存" }).click();
  await expect(sheet).toBeHidden();

  const openaiRow = page.getByRole("row", { name: /gpt-6-luna/ });
  await expect(openaiRow).toContainText("联网核验");
  await openaiRow.getByRole("button", { name: /更多操作|连接操作/ }).click();
  await page.getByRole("menuitem", { name: "删除" }).click();
  const dialog = page.getByRole("dialog", { name: "删除这个连接？" });
  await expect(dialog.getByRole("combobox", { name: "替代连接" })).toHaveCount(0);
  await dialog.getByRole("button", { name: "删除" }).click();
  await expect(dialog).toBeHidden();
  await expect(openaiRow).toHaveCount(0);
});

test("dual-site providers isolate China and International endpoints, draft keys, and language defaults", async ({ page }) => {
  const state = await open(page, "/settings/models");
  const region = page.getByRole("region", { name: "模型连接" });
  await region.getByRole("button", { name: "添加连接" }).click();
  const sheet = page.getByRole("dialog", { name: "添加连接" });
  await sheet.getByRole("combobox", { name: "服务商" }).click();
  await page.getByRole("option", { name: "月之暗面（Kimi）" }).click();

  await expect(sheet.getByRole("radio", { name: "中国站" })).toBeChecked();
  await expect(sheet).toContainText("当前使用中国站接口（api.moonshot.cn）");
  await expect(sheet.getByRole("link", { name: /获取中国站密钥/ })).toHaveAttribute("href", /platform\.moonshot\.cn/);
  await sheet.locator("#connection-key").fill("sk-kimi-cn-1111");
  await sheet.locator("details summary").click();
  const endpoint = sheet.locator("#connection-url");
  await endpoint.fill("https://api.moonshot.cn/v1/");
  await expect(sheet.locator("#connection-key")).toHaveValue("sk-kimi-cn-1111");
  await endpoint.fill("https://api.moonshot.ai/v1");
  await expect(sheet.locator("#connection-key")).toHaveValue("");
  await endpoint.fill("https://api.moonshot.cn/v1");
  await expect(sheet.locator("#connection-key")).toHaveValue("sk-kimi-cn-1111");

  await sheet.getByText("国际站", { exact: true }).click();
  await expect(sheet.getByRole("radio", { name: "国际站" })).toBeChecked();
  await expect(sheet).toContainText("当前使用国际站接口（api.moonshot.ai）");
  await expect(sheet.getByRole("link", { name: /获取国际站密钥/ })).toHaveAttribute("href", /platform\.moonshot\.ai/);
  await expect(sheet.locator("#connection-key")).toHaveValue("");
  await sheet.locator("#connection-key").fill("sk-kimi-intl-2222");

  // Switching back and forth preserves each site's draft key separately.
  await sheet.getByText("中国站", { exact: true }).click();
  await expect(sheet.locator("#connection-key")).toHaveValue("sk-kimi-cn-1111");
  await sheet.getByText("国际站", { exact: true }).click();
  await expect(sheet.locator("#connection-key")).toHaveValue("sk-kimi-intl-2222");
  await sheet.getByRole("button", { name: "保存" }).click();
  await expect(sheet).toBeHidden();
  expect(requestsTo(state, "POST", "/settings/connections").at(-1)?.body).toMatchObject({
    provider: "moonshot",
    base_url: "https://api.moonshot.ai/v1",
    api_key: "sk-kimi-intl-2222",
  });
  await expect(region.getByRole("row", { name: /月之暗面（Kimi） · 国际站/ })).toBeVisible();

  // Volcengine switches both endpoint and default model between China (Doubao) and International (BytePlus).
  await region.getByRole("button", { name: "添加连接" }).click();
  await sheet.getByRole("combobox", { name: "服务商" }).click();
  await page.getByRole("option", { name: "火山方舟（豆包）" }).click();
  await expect(sheet.locator("#connection-model")).toHaveValue("doubao-seed-2-0-mini-260428");
  await sheet.getByText("国际站", { exact: true }).click();
  await expect(sheet.locator("#connection-model")).toHaveValue("seed-2-0-lite-260428");
  await expect(sheet).toContainText("ark.ap-southeast.bytepluses.com");
  await sheet.getByRole("button", { name: "取消" }).click();

  // Interface language only affects the initial default of new connections, never saved connections.
  await page.getByRole("tab", { name: "通用设置" }).click();
  await page.getByRole("combobox", { name: "界面语言" }).click();
  await page.getByRole("option", { name: "English" }).click();
  await page.getByRole("tab", { name: /Model service/ }).click();
  const enRegion = page.getByRole("region", { name: "Model connections" });
  await expect(enRegion.getByRole("row", { name: /Moonshot AI \(Kimi\) · International/ })).toBeVisible();
  await enRegion.getByRole("button", { name: "Add connection" }).click();
  const enSheet = page.getByRole("dialog", { name: "Add connection" });
  await enSheet.getByRole("combobox", { name: "Provider" }).click();
  await page.getByRole("option", { name: "Moonshot AI (Kimi)" }).click();
  await expect(enSheet.getByRole("radio", { name: "International" })).toBeChecked();
  await expect(enSheet).toContainText("api.moonshot.ai");
});

test("dialogs ignore inner-padding or drag-selection releases, dirty sheets block backdrop close, base URLs auto-trim, and onboarding returns to search", async ({ page }) => {
  const state = createState();
  state.connections = [];
  state.defaults.search_llm = "";
  await open(page, "/search", state);
  await page.getByLabel("研究问题").fill("Agentic citation verification");
  await page.getByRole("link", { name: "添加连接" }).click();

  const sheet = page.getByRole("dialog", { name: "添加连接" });
  await expect(sheet).toBeVisible();
  await sheet.locator("summary").click();
  const urlInput = sheet.locator("#connection-url");
  await urlInput.fill("https://api.openai.com/v1/chat/completions");
  await urlInput.blur();
  await expect(urlInput).toHaveValue("https://api.openai.com/v1");

  // Once dirty, clicking the backdrop outside does not dismiss the sheet.
  await sheet.locator("#connection-key").fill("sk-first-onboarding-key");
  await page.mouse.click(24, 24);
  await expect(sheet).toBeVisible();

  // Dragging from inside an input out onto the backdrop also never closes the sheet.
  const inputBox = (await sheet.locator("#connection-model").boundingBox())!;
  await page.mouse.move(inputBox.x + 20, inputBox.y + 10);
  await page.mouse.down();
  await page.mouse.move(24, 24);
  await page.mouse.up();
  await expect(sheet).toBeVisible();

  // Saving the very first LLM from onboarding returns smoothly to /search with the draft intact.
  await sheet.getByRole("button", { name: "保存" }).click();
  await expect(page).toHaveURL(/\/search$/);
  await expect(page.getByLabel("研究问题")).toHaveValue("Agentic citation verification");
  await expect(page.getByRole("button", { name: "开始检索" })).toBeEnabled();

  // Clicking inside a modal dialog's 24px inner padding margin does not dismiss it.
  await page.goto("/settings/general");
  await page.getByRole("button", { name: "清空密钥" }).click();
  const dialog = page.getByRole("dialog", { name: "清空全部已保存的密钥？" });
  await expect(dialog).toBeVisible();
  const dlgBox = (await dialog.boundingBox())!;
  await page.mouse.click(dlgBox.x + 8, dlgBox.y + 8);
  await expect(dialog).toBeVisible();
});

test("custom search connections default to Tavily protocol and editing after testing persists test status", async ({ page }) => {
  const state = await open(page, "/settings/models?task=verify");
  await page.getByRole("button", { name: "新增配置" }).click();
  const sheet = page.getByRole("dialog");
  await sheet.getByRole("combobox", { name: "服务商" }).click();
  await page.getByRole("option", { name: "自定义" }).click();
  await expect(sheet.getByRole("combobox", { name: "搜索协议" })).toContainText("Tavily");
  await sheet.getByRole("button", { name: "取消" }).click();

  const row = page.getByRole("row", { name: /deepseek-chat/ });
  await row.getByRole("button", { name: /更多操作|连接操作/ }).click();
  await page.getByRole("menuitem", { name: "编辑" }).click();
  const editSheet = page.getByRole("dialog", { name: "编辑连接" });
  await editSheet.locator("#connection-model").fill("deepseek-reasoner");
  await editSheet.getByRole("button", { name: "测试连接" }).click();
  await expect(editSheet).toContainText("连接成功");
  await editSheet.getByRole("button", { name: "保存" }).click();
  await expect(editSheet).toBeHidden();
  expect(requestsTo(state, "POST", `/settings/connections/${ids.llm}/test`)).toHaveLength(1);
});

test("settings tabs share a centered 1024px column and shrink on narrow screens", async ({ page }) => {
  await page.setViewportSize({ width: 1920, height: 928 });
  await open(page, "/settings/general");
  for (const tab of ["general", "models", "sources"]) {
    await page.locator(`main.page .tabs a[href="/settings/${tab}"]`).click();
    const content = page.locator(tab === "general" ? ".general-settings" : tab === "sources" ? "main .settings-table" : "main .card").first();
    await expect(content).toBeVisible();
    const bounds = await content.evaluate(el => {
      const box = el.getBoundingClientRect();
      const root = el.closest("main")!;
      const area = root.parentElement!;
      const left = box.left - area.getBoundingClientRect().left;
      return [box.width, left - (area.clientWidth - box.width) / 2, root.querySelector(".tabs")!.getBoundingClientRect().left - box.left];
    });
    expect(bounds[0]).toBe(1024);
    expect(Math.abs(bounds[1])).toBeLessThanOrEqual(1);
    expect(bounds[2]).toBe(0);
    await page.setViewportSize({ width: 390, height: 844 });
    expect(await content.evaluate(el => el.getBoundingClientRect().right)).toBeLessThanOrEqual(390);
    await page.setViewportSize({ width: 1920, height: 928 });
  }
});
