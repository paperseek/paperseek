import { readFile } from "node:fs/promises";
import { expect, test, type Page } from "@playwright/test";
import { createState } from "./mock-backend";
import { noHorizontalOverflow, open } from "./workspace-helpers";

async function mockJob(page: Page, result: (job: any) => object) {
  let record = {};
  await page.route("**/verification/jobs", route => {
    const job = route.request().postDataJSON();
    record = { id: "saved-check", use_model: job.use_model, ...result(job) };
    return route.fulfill({ status: 202, json: { id: "saved-check" } });
  });
  await page.route("**/verification/history/saved-check", route => route.fulfill({ json: record }));
}

test("saved verification resumes pending rows and the black new button always starts empty", async ({ page }) => {
  await open(page, "/verification");
  const saved = { id: "saved-check", title: "History test", created_at: new Date().toISOString(), paper_count: 2, use_model: false };
  const rows = [1, 2].map(row => ({ row, raw: "Reference " + row }));
  const checked = (reference: typeof rows[number]) => ({
    reference, verdict: "verified", model: "off", checks: [], issues: [], candidates: [],
  });
  await page.route("**/verification/history?*", route => route.fulfill({ json: { items: [saved], total_count: 1, next_offset: null } }));
  const calls: string[] = [];
  await page.route("**/verification/history/saved-check", route => route.fulfill({ json: {
    ...saved, rows: rows.map(citation => ({ citation, result: calls.length || citation.row === 1 ? checked(citation) : null })),
  } }));
  await page.route("**/verification/jobs", route => {
    const job = route.request().postDataJSON();
    expect(job.serial).toBe(true);
    calls.push(job.record_id);
    expect(job.references).toEqual(rows);
    return route.fulfill({ json: saved });
  });
  await page.reload();
  const create = page.locator(".sb-new").getByRole("link", { name: "新建核验" });
  await expect(create).toBeVisible();
  await page.locator(".sb-scroll").getByText(saved.title).click();
  await page.reload();
  await expect(page.locator(".entry .verified")).toHaveCount(1);
  const mode = page.getByRole("combobox", { name: "核验方式" });
  await expect(mode).toContainText("并发（4 条）");
  await mode.click();
  await page.getByRole("option", { name: "串行（1 条）" }).click();
  await page.reload();
  await expect(mode).toContainText("串行（1 条）");
  await page.getByRole("button", { name: "继续核验" }).click();
  await expect(page.locator(".entry .verified")).toHaveCount(2);
  expect(calls).toEqual([saved.id]);
  await create.click();
  await page.locator("textarea").fill("draft");
  await create.click();
  await expect(page.locator("textarea")).toHaveValue("");
  await page.locator(".sb-label a").click();
  await expect(page.locator("table").getByText(saved.title)).toBeVisible();
});

test("preview keeps duplicates, verifies each unique citation once, and exports the evidence", async ({ page }) => {
  await open(page, "/search");
  await page.getByRole("link", { name: "文献核验" }).click();
  const raw = "10.1038/nature14539";
  const reference = { row: 1, raw, doi: raw, style: "identifier" };
  let calls = 0;
  await page.route("**/verification/preview?*", route => {
    expect(route.request().postData()).toBe([raw, raw].join("\n"));
    return route.fulfill({ json: { references: [reference, { ...reference, row: 2 }], columns: [], sheets: [] } });
  });
  await mockJob(page, job => {
    calls++;
    expect(job.use_model).toBe(false);
    expect(job.references).toHaveLength(2);
    expect(job.serial).toBeUndefined();
    const result = {
      reference, model: "off", verdict: "identifier_only", issues: ["identifier_only"],
      checks: [{ source: "crossref", via: "doi", status: "found", count: 1 }],
      candidates: [{ title: "Deep learning", doi: raw, source: "crossref", via: "doi", link: "https://doi.org/" + raw, differences: [] }],
    };
    return { rows: [{ citation: reference, result }, { citation: job.references[1] }] };
  });
  await page.getByRole("textbox", { name: /每行一条/ }).fill([raw, raw].join("\n"));
  await page.getByRole("button", { name: "预览引文" }).click();
  await expect(page.locator(".entry")).toHaveCount(2);
  expect(calls).toBe(0);
  await page.getByRole("button", { name: "开始核验" }).click();
  await expect(page.locator(".entry .verified")).toHaveCount(2);
  expect(calls).toBe(1);
  await page.locator("summary").last().click();
  await expect(page.getByText("与第 1 行重复")).toBeVisible();
  await expect(page.getByRole("link", { name: "查看来源" })).toHaveAttribute("href", "https://doi.org/" + raw);
  const exported = page.waitForEvent("download");
  await page.getByRole("button", { name: "导出" }).click();
  await page.getByRole("menuitem", { name: "导出 CSV" }).click();
  expect((await exported).suggestedFilename()).toMatch(/verification\.csv$/);
  await page.setViewportSize({ width: 375, height: 780 });
  expect(await noHorizontalOverflow(page)).toBe(true);
});

test("verification displays and exports the issue and online years separately", async ({ page }) => {
  await open(page, "/verification");
  const reference = { row: 1, raw: "Example (2023) 35(2)", year: "2023", volume: "35", issue: "2" };
  await page.route("**/verification/preview?*", route => route.fulfill({
    json: { references: [reference], columns: [], sheets: [] },
  }));
  await mockJob(page, () => ({ rows: [{ citation: reference, result: {
    reference, verdict: "metadata_mismatch", model: "off", issues: ["fields_differ"], checks: [],
    doi_checks: [{ doi: "10.1234/example", origin: "candidate", status: "resolved", publisher: false }],
    candidates: [{ title: "Example", source: "crossref", via: "title", year: "2024", online_year: "2023", differences: ["year"] }],
  } }] }));
  await page.getByRole("textbox", { name: /每行一条/ }).fill(reference.raw);
  await page.getByRole("button", { name: "预览引文" }).click();
  await page.getByRole("button", { name: "开始核验" }).click();
  await expect(page.locator("summary .status")).toHaveText("需人工核对");
  await page.locator("summary").click();
  await expect(page.getByRole("link", { name: /10.1234\/example/ })).toHaveAttribute("href", "https://doi.org/10.1234/example");
  await expect(page.locator("p.attempt")).toContainText("候选 DOI");
  await expect(page.locator("p.attempt")).toContainText("已解析 · 未获取到匹配的出版页记录");
  const comparison = page.locator(".comparison");
  await expect(comparison).toContainText("卷期年 2024");
  await expect(comparison).toContainText("在线发表 2023");
  await expect(comparison.locator(".failure")).toContainText("年份");
  const exported = page.waitForEvent("download");
  await page.getByRole("button", { name: "导出" }).click();
  await page.getByRole("menuitem", { name: "导出 CSV" }).click();
  const csv = await readFile(await (await exported).path(), "utf8");
  expect(csv).toContain('"candidate_year","online_year"');
  expect(csv.trim()).toContain('"2024","2023","candidate:10.1234/example:resolved:false"');
});

test("a merged record with only the first page never marks the cited range as different", async ({ page }) => {
  await open(page, "/verification");
  const reference = { row: 1, raw: "Cohen (1990) 128-152", year: "1990", pages: "128-152" };
  await page.route("**/verification/preview?*", route => route.fulfill({
    json: { references: [reference], columns: [], sheets: [] },
  }));
  await mockJob(page, () => ({ rows: [{ citation: reference, result: {
    reference, verdict: "verified", model: "off", issues: ["last_page_unconfirmed"], checks: [],
    candidates: [{ source: "openalex", sources: ["openalex", "crossref"], via: "title", year: "1990",
      pages: "128", missing: ["last_page"], differences: [], field_sources: { year: "crossref", pages: "openalex" } }],
  } }] }));
  await page.getByRole("textbox", { name: /每行一条/ }).fill(reference.raw);
  await page.getByRole("button", { name: "预览引文" }).click();
  await page.getByRole("button", { name: "开始核验" }).click();
  await expect(page.locator("summary .status")).toHaveText("已核实");
  await page.locator("summary").click();
  await expect(page.locator(".candidate strong")).toContainText("OpenAlex + Crossref");
  await expect(page.locator(".comparison")).toContainText("1990 · Crossref");
  await expect(page.locator(".comparison")).toContainText("128 · 起始页一致，尾页未确认 · OpenAlex");
  await expect(page.locator(".comparison .failure")).toHaveCount(0);
  const exported = page.waitForEvent("download");
  await page.getByRole("button", { name: "导出" }).click();
  await page.getByRole("menuitem", { name: "导出 CSV" }).click();
  expect(await readFile(await (await exported).path(), "utf8")).toContain("last_page_unconfirmed");
});

test("sheet and column selection re-preview the original file in English", async ({ page }) => {
  await open(page, "/verification", undefined, "en");
  await expect(page.locator(".hdr h1")).toHaveText("Reference Verification");
  const seen: string[] = [];
  await page.route("**/verification/preview?*", route => {
    const params = new URL(route.request().url()).searchParams;
    seen.push([params.get("format"), params.get("sheet"), params.get("column")].join("/"));
    return route.fulfill({ json: { references: [{ row: 2, raw: "sample" }], sheets: ["A", "B"], columns: ["ID", "Ref"] } });
  });
  await page.locator('input[type="file"]').setInputFiles({ name: "input.xlsx", mimeType: "application/octet-stream", buffer: Buffer.from("fixture") });
  await expect(page.locator('input[type="file"]')).toHaveValue("");  // The same file can be chosen again after Remove.
  await page.getByRole("button", { name: "Preview references" }).click();
  await page.getByRole("combobox", { name: "Sheet" }).click();
  await page.getByRole("option", { name: "B", exact: true }).click();
  await page.getByRole("combobox", { name: "Citation column" }).click();
  await page.getByRole("option", { name: "2 · Ref" }).click();
  await expect.poll(() => seen).toEqual(["xlsx/0/-1", "xlsx/1/-1", "xlsx/1/1"]);
  await page.locator("summary").click();
  await page.getByLabel("Title", { exact: true }).fill("A corrected title");
  await expect(page.locator("summary")).toContainText("A corrected title");
});

test("an invalid citation points to its fields and can be corrected", async ({ page }) => {
  await open(page, "/verification");
  await page.route("**/verification/preview?*", route => route.fulfill({
    json: { references: [{ row: 1, raw: "PMID:42", pmid: "42" }], sheets: [], columns: [] },
  }));
  await mockJob(page, job => ({ rows: [{ citation: job.references[0] }], progress: { running: false, failed: [1] } }));
  await page.getByRole("textbox", { name: /每行一条/ }).fill("PMID:42");
  await page.getByRole("button", { name: "预览引文" }).click();
  await page.getByRole("button", { name: "开始核验" }).click();
  await expect(page.locator(".entry .error")).toHaveCount(1);
  await page.locator("summary").click();
  await expect(page.getByRole("alert")).toHaveText("本条核验失败，请稍后重试。");
  await page.getByLabel("PMID", { exact: true }).fill("43");
  await expect(page.locator(".entry .pending")).toHaveCount(1);
});

test("field comparison is distinct from parsing and the time limit is distinct from a source failure", async ({ page }) => {
  await open(page, "/verification");
  const reference = { row: 1, raw: "Chen et al. (2025). Open source innovation.", title: "Open source innovation" };
  await page.route("**/verification/preview?*", route => route.fulfill({
    json: { references: [reference], sheets: [], columns: [] },
  }));
  await mockJob(page, () => ({ rows: [{ citation: reference, result: {
    reference, model: "assisted", parsing_model: "off", wording_model: "assisted",
    verdict: "inconclusive", issues: ["incomplete"], candidates: [],
    checks: [{ source: "openalex", via: "title", status: "budget_exhausted", count: 0 }],
  } }] }));
  await page.getByRole("textbox", { name: /每行一条/ }).fill(reference.raw);
  await page.getByRole("button", { name: "预览引文" }).click();
  await page.getByText("AI 辅助", { exact: true }).click();
  await expect(page.getByRole("checkbox", { name: "联网核验" })).toBeDisabled();
  await page.getByRole("button", { name: "开始核验" }).click();
  await expect(page.locator(".entry .inconclusive")).toHaveCount(1);
  await page.locator("summary").click();
  await expect(page.locator(".entry")).toContainText("AI 已比对题名、作者或出处的写法");
  await expect(page.locator(".entry")).not.toContainText("AI 辅助识别");
  await expect(page.locator(".attempt")).toContainText("已达核验时限");
});

for (const enabled of [false, true]) {
  test("web verification requires batch consent: " + enabled, async ({ page }) => {
    const state = createState();
    Object.assign(state.defaults, { search: "test-search", web_mode: enabled ? "manual" : "automatic" });
    await open(page, "/verification", state);
    const references = [1, 2].map(row => ({ row, raw: "Reference " + row }));
    await page.route("**/verification/preview?*", route => route.fulfill({ json: { references, columns: [], sheets: [] } }));
    const calls: boolean[] = [];
    await mockJob(page, job => {
      calls.push(job.use_web);
      return { rows: references.map(reference => ({ citation: reference, result: {
        reference, verdict: reference.row === 2 && !job.use_web ? "inconclusive" : "verified",
        model: "off", issues: [], checks: [], candidates: [],
        web: job.use_web && reference.row === 2 ? { provider: "brave", model: "search", checked_at: "2026-12-25T08:00:00Z",
          sources: [{ title: "Other result", url: "https://example.org/article", fields: [] },
            { title: "Source page", url: "https://eric.ed.gov/?id=EJ406851", fields: ["pages"] }] } : null,
      } })) };
    });
    await page.locator("textarea").fill("Reference 1\nReference 2");
    await page.getByRole("button", { name: "预览引文" }).click();
    await expect(page.getByRole("checkbox", { name: "联网核验" })).not.toBeChecked();
    if (enabled) await page.getByText("联网核验", { exact: true }).click();
    await page.getByRole("button", { name: "开始核验" }).click();
    await expect(page.locator(".overview h2")).toContainText("2 / 2");
    await page.locator("summary").last().click();
    await expect(page.getByRole("button", { name: /补查|追加 AI/ })).toHaveCount(0);
    if (!enabled) {
      await expect(page.locator(".entry .inconclusive")).toBeVisible();
      expect(calls).toEqual([false]);
      return;
    }
    await expect(page.getByRole("link", { name: /Source page/ })).toHaveAttribute("href", "https://eric.ed.gov/?id=EJ406851");
    await expect(page.getByRole("link", { name: /Other result/ })).toBeHidden();
    await page.getByRole("button", { name: /仅供查阅的线索/ }).click();
    await expect(page.getByRole("link", { name: /Other result/ })).toBeVisible();
    await page.evaluate(() => document.documentElement.classList.add("dark"));
    await expect(page.locator(".entry .status").first()).toHaveCSS("color", "rgb(134, 239, 172)");
    await expect(page.locator(".segments .verified")).toHaveCSS("background-color", "rgb(34, 197, 94)");
    await expect(page.locator(".legend .inconclusive")).toHaveCSS("background-color", "rgb(234, 179, 8)");
    expect(calls).toEqual([true]);
  });
}

test("verification import shares the creation layout and keeps mobile inputs readable", async ({ page }) => {
  await page.setViewportSize({ width: 1440, height: 920 });
  await open(page, "/verification");
  await expect(page.locator("main.verification")).toHaveCSS("width", "760px");
  for (const width of [900, 640, 390]) {
    await page.setViewportSize({ width, height: 850 });
    await expect(page.locator(".verification textarea")).toHaveCSS("font-size", "16px");
    expect(await noHorizontalOverflow(page)).toBe(true);
  }
});

test("badges, counts and proportional segments cover all results independently of the filter", async ({ page }) => {
  await open(page, "/verification");
  const verdicts = ["verified", "identifier_only", "metadata_mismatch", "identifier_conflict", "suspected_not_found", "inconclusive", "parse_failed"];
  const references = verdicts.map((raw, i) => ({ row: i + 1, raw }));
  await page.route("**/verification/preview?*", route => route.fulfill({ json: { references, columns: [], sheets: [] } }));
  await mockJob(page, () => ({ rows: references.map(reference => ({ citation: reference,
    result: { reference, verdict: reference.raw, model: "off", issues: [], checks: [], candidates: [] } })) }));
  await page.locator("textarea").fill(verdicts.join("\n"));
  await page.getByRole("button", { name: "预览引文" }).click();
  await page.getByRole("button", { name: "开始核验" }).click();
  await expect(page.locator(".overview h2")).toContainText("7 / 7");
  await expect(page.locator("summary .status")).toHaveText(["已核实", "已核实", "需人工核对", "需人工核对", "无法匹配", "需人工核对", "需人工核对"]);
  const bar = page.getByRole("progressbar");
  await expect(bar).toHaveAttribute("aria-valuenow", "7");
  await expect(bar.locator("span")).toHaveCount(3);
  const widths = () => bar.locator("span").evaluateAll(segments => segments.map(el =>
    Math.round(el.getBoundingClientRect().width * 7 / el.parentElement!.getBoundingClientRect().width)));
  expect(await widths()).toEqual([2, 4, 1]);
  const filter = page.getByRole("combobox", { name: "筛选结果" });
  await filter.click();
  await expect(page.getByRole("option")).toHaveText(["全部 (7)", "已核实 (2)", "需人工核对 (4)", "无法匹配 (1)"]);
  await page.getByRole("option", { name: "无法匹配 (1)" }).click();
  await expect(page.locator("summary .status")).toHaveText("无法匹配");
  expect(await widths()).toEqual([2, 4, 1]);
});

test("only completed searches with no plausible records show no match", async ({ page }) => {
  await open(page, "/verification");
  const miss = { source: "openalex", via: "title", status: "no_match", count: 0 };
  const offline = { ...miss, source: "wanfang", status: "unavailable" };
  const unrelated = { source: "openalex", via: "title", title: "Unrelated", similarity: 0.2, matches: [], differences: ["title"] };
  const cases = [
    { checks: [miss] },
    { checks: [miss, offline], issues: ["nssd_timeout"] },
    { checks: [miss], issues: ["publisher_timeout"] },
    { checks: [{ ...miss, count: 1 }, offline], candidates: [unrelated] },
    { checks: [offline, { ...miss, status: "no_key" }] },
    { checks: [{ ...miss, via: "doi" }, offline] },
    { checks: [{ ...miss, status: "partial", count: 1 }], candidates: [{ ...unrelated, similarity: 0.8 }] },
    { checks: [miss], web: { provider: "tavily", sources: [{ fields: ["title", "authors"] }] } },
  ];
  const references = cases.map((_, i) => ({ row: i + 1, raw: "Example " + i, title: "Example " + i }));
  await page.route("**/verification/preview?*", route => route.fulfill({ json: { references, columns: [], sheets: [] } }));
  await mockJob(page, () => ({ rows: references.map((reference, i) => ({ citation: reference,
    result: { reference, verdict: "inconclusive", model: "off", issues: [], candidates: [], ...cases[i] } })) }));
  await page.locator("textarea").fill(references.map(ref => ref.raw).join("\n"));
  await page.getByRole("button", { name: "预览引文" }).click();
  await page.getByRole("button", { name: "开始核验" }).click();
  await expect(page.locator("summary .status")).toHaveText([
    "无法匹配", "需人工核对", "需人工核对", "无法匹配", "需人工核对", "需人工核对", "需人工核对", "需人工核对",
  ]);
  await expect(page.getByRole("progressbar")).toHaveAttribute("aria-valuetext", "已核实 (0) · 需人工核对 (6) · 无法匹配 (2)");
});

test("retrying interrupted web verification preserves completed checks", async ({ page }) => {
  const state = createState();
  Object.assign(state.defaults, { search: "test-search" });
  await open(page, "/verification", state);
  const reference = { row: 1, raw: "Example" };
  const result = { reference, verdict: "metadata_mismatch", model: "off", issues: [], checks: [], candidates: [] };
  await page.route("**/verification/preview?*", route => route.fulfill({ json: { references: [reference], columns: [], sheets: [] } }));
  const calls: Array<string | null> = [];
  await mockJob(page, job => {
    expect(job.use_web).toBe(true);
    calls.push(job.record_id);
    return calls.length === 1
      ? { rows: [{ citation: reference, result }], progress: { running: false, use_web: true, web_current: 1, error: "web_timeout" } }
      : { rows: [{ citation: reference, result: { ...result, verdict: "verified", web: { provider: "brave", sources: [] } } }] };
  });
  await page.locator("textarea").fill(reference.raw);
  await page.getByRole("button", { name: "预览引文" }).click();
  await page.getByText("联网核验", { exact: true }).click();
  await page.getByRole("button", { name: "开始核验" }).click();
  await expect(page.getByRole("alert")).toContainText("原核验结果已保留");
  await expect(page.locator("summary .status")).toHaveText("需人工核对");
  await page.reload();
  await page.getByRole("button", { name: "继续核验" }).click();
  await expect(page.locator("summary .status")).toHaveText("已核实");
  expect(calls).toEqual([null, "saved-check"]);
});

test("leaving a running batch detaches without pausing, and reload only observes", async ({ page }) => {
  await open(page, "/verification");
  const citation = { raw: "Background verification", row: 1 };
  const requests: string[] = [];
  let running = true;
  await page.route("**/verification/preview?*", route => route.fulfill({ json: { references: [citation], columns: [], sheets: [] } }));
  await page.route("**/verification/jobs", route => {
    requests.push("start");
    return route.fulfill({ status: 202, json: { id: "running" } });
  });
  await page.route("**/verification/history/running", route => route.fulfill({ json: {
    rows: [1, 2].map(row => ({ citation: { raw: "Paper " + row, row } })),
    progress: { running, active: 1, active_rows: running ? [1, 2] : [] }, use_model: false,
  } }));
  await page.route("**/verification/history/running/pause", route => {
    requests.push("pause");
    running = false;
    return route.fulfill({ status: 204 });
  });
  await page.locator("textarea").fill(citation.raw);
  await page.getByRole("button", { name: "预览引文" }).click();
  await page.getByRole("button", { name: "开始核验" }).click();
  await expect(page.getByText(/核验在后台运行/)).toBeVisible();
  await page.getByRole("link", { name: "文献检索" }).click();
  await page.goto("/verification/running");
  await page.reload();
  await expect(page.getByRole("button", { name: "暂停" })).toBeVisible();
  await expect(page.getByText("核验中", { exact: true })).toHaveCount(2);
  expect(requests).toEqual(["start"]);
  await page.getByRole("button", { name: "暂停" }).click();
  await expect(page.getByRole("button", { name: "继续核验" })).toBeVisible();
  expect(requests).toEqual(["start", "pause"]);
});

test("old batches reuse a later successful duplicate for an earlier failed row", async ({ page }) => {
  const citation = { row: 2, raw: "Duplicate" };
  const result = { reference: citation, model: "off", verdict: "verified", issues: [], checks: [], candidates: [] };
  const rows = [{ citation: { ...citation, row: 1 } }, { citation, result }];
  await open(page, "/verification");
  await page.route("**/verification/history/duplicates", route => route.fulfill({
    json: { id: "duplicates", use_model: false, rows, progress: { running: false, failed: [1] } },
  }));
  await page.goto("/verification/duplicates");
  await expect(page.locator(".entry .verified")).toHaveCount(2);
  await page.locator("summary").first().click();
  await expect(page.getByText("与第 2 行重复")).toBeVisible();
  await expect(page.getByText("重试未完成项")).toHaveCount(0);
});

test("reopening a finished batch requires web consent and confirms a changed service", async ({ page }) => {
  const state = createState();
  Object.assign(state.defaults, { search: "active" });
  const citation = { row: 1, raw: "Reference" };
  const result = { reference: citation, model: "off", verdict: "inconclusive", issues: [], checks: [], candidates: [],
    web: { provider: "brave", model: "search", sources: [] } };
  const saved = { id: "retry", use_model: false, rows: [{ citation, result }] };
  const requests: boolean[][] = [];
  await open(page, "/verification", state);
  await page.route("**/verification/history/retry", route => route.fulfill({ json: saved }));
  await page.route("**/verification/jobs", route => {
    const job = route.request().postDataJSON();
    requests.push([job.use_web, job.confirm_web_change]);
    if (job.use_web && !job.confirm_web_change) return route.fulfill({ status: 409, json: { error: { code: "web_changed" } } });
    return route.fulfill({ status: 202, json: saved });
  });
  await page.goto("/verification/retry");
  await page.reload();
  await expect(page.getByRole("checkbox", { name: "联网核验" })).not.toBeChecked();
  await page.getByText("重试未完成项").click();
  await page.getByText("联网核验", { exact: true }).click();
  await page.getByText("重试未完成项").click();
  await expect(page.getByRole("alert")).toContainText("原搜索服务");
  await page.getByText("确认使用当前服务").click();
  await expect(page.getByText("重试未完成项")).toBeEnabled();
  expect(requests).toEqual([[false, false], [true, false], [true, true]]);
});

test("a settings detour preserves the unsubmitted verification draft", async ({ page }) => {
  await open(page, "/verification");
  await page.locator("textarea").first().fill("Sample draft for service setup");
  await page.evaluate(() => {
    history.pushState(null, "", "/settings/models?task=verify");
    window.dispatchEvent(new PopStateEvent("popstate"));
  });
  await expect(page.locator(".verification")).toHaveCount(0);
  await page.goBack();
  await expect(page.locator("textarea").first()).toHaveValue("Sample draft for service setup");
});

test("legend pills filter rows, expand review items, and export verified-only vs all BibTeX cleanly", async ({ page }) => {
  await open(page, "/verification");
  const ref1 = { row: 1, raw: "10.1038/nature14539", doi: "10.1038/nature14539" };
  const ref2 = { row: 2, raw: "Smith (2022). Sample study. J. Test.", title: "Sample study", authors: "John Smith", year: "2022", venue: "J. Test." };
  const ref3 = { row: 3, raw: "Ghost paper (2099)", title: "Ghost paper", year: "2099" };
  await page.route("**/verification/preview?*", route => route.fulfill({
    json: { references: [ref1, ref2, ref3], columns: [], sheets: [] },
  }));
  await mockJob(page, () => ({
    rows: [
      {
        citation: ref1,
        result: {
          reference: ref1, verdict: "identifier_only", model: "off", issues: ["identifier_only"], checks: [],
          candidates: [{
            title: "Deep learning", authors: "Yann LeCun, Yoshua Bengio, Geoffrey Hinton", year: "2015",
            venue: "Nature", volume: "521", pages: "436-444", doi: "10.1038/nature14539",
            source: "crossref", via: "doi", differences: [],
          }],
        },
      },
      {
        citation: ref2,
        result: {
          reference: ref2, verdict: "metadata_mismatch", model: "off", issues: ["fields_differ"], checks: [],
          candidates: [{ title: "Sample study", year: "2023", source: "crossref", via: "title", differences: ["year"] }],
        },
      },
      {
        citation: ref3,
        result: {
          reference: ref3, verdict: "suspected_not_found", model: "off", issues: [], checks: [], candidates: [],
        },
      },
    ],
  }));
  await page.locator("textarea").fill([ref1.raw, ref2.raw, ref3.raw].join("\n"));
  await page.getByRole("button", { name: "预览引文" }).click();
  await page.getByRole("button", { name: "开始核验" }).click();
  await expect(page.locator(".entry")).toHaveCount(3);
  await expect(page.locator(".diff-hint")).toHaveText(["差异：年份"]);

  await page.getByRole("button", { name: "展开需核对项" }).click();
  await expect(page.locator("details.entry[open]")).toHaveCount(2);
  await page.getByRole("button", { name: "全部收起" }).click();
  await expect(page.locator("details.entry[open]")).toHaveCount(0);

  const reviewPill = page.locator(".legend-pill", { hasText: "需人工核对 1" });
  await reviewPill.click();
  await expect(reviewPill).toHaveAttribute("aria-pressed", "true");
  await expect(page.locator(".entry")).toHaveCount(1);
  await expect(page.locator("summary .status")).toHaveText(["需人工核对"]);
  await reviewPill.click();
  await expect(page.locator(".entry")).toHaveCount(3);

  const verifiedDownload = page.waitForEvent("download");
  await page.getByRole("button", { name: "导出" }).click();
  await page.getByRole("menuitem", { name: /BibTeX（仅已核实）/ }).click();
  const verifiedFile = await verifiedDownload;
  expect(verifiedFile.suggestedFilename()).toBe("paperseek-verified.bib");
  const verifiedBib = await readFile(await verifiedFile.path(), "utf8");
  expect(verifiedBib).toContain("@article{lecun2015deep,");
  expect(verifiedBib).toContain("title = {Deep learning}");
  expect(verifiedBib).toContain("pages = {436--444}");
  expect(verifiedBib).not.toContain("Sample study");
  expect(verifiedBib).not.toContain("Ghost paper");

  const allDownload = page.waitForEvent("download");
  await page.getByRole("button", { name: "导出" }).click();
  await page.getByRole("menuitem", { name: /BibTeX（全部条目）/ }).click();
  const allFile = await allDownload;
  expect(allFile.suggestedFilename()).toBe("paperseek-verification.bib");
  const allBib = await readFile(await allFile.path(), "utf8");
  expect(allBib).toContain("title = {Deep learning}");
  expect(allBib).toContain("year = {2022}");
  expect(allBib).not.toContain("year = {2023}");
  expect(allBib).toContain("note = {PaperSeek: Needs review (differs: year)}");
  expect(allBib).toContain("note = {PaperSeek: No match}");
});

test("a single edition retains its ISBN and publisher in the verified BibTeX export", async ({ page }) => {
  await open(page, "/verification");
  const citation = { row: 1, raw: "Example publication", title: "Example publication", kind: "[M]", isbn: "0521405998", edition: "2" };
  await page.route("**/verification/preview?*", route => route.fulfill({
    json: { references: [citation], columns: [], sheets: [] },
  }));
  await mockJob(page, () => ({ rows: [{ citation, result: {
    reference: citation, verdict: "verified", model: "off", issues: [], checks: [],
    candidates: [{ title: citation.title, authors: "Elinor Ostrom", year: "2025",
      publisher: "Cambridge University Press", source: "Google Books", via: "doi", differences: [] }],
  } }] }));
  await page.locator("textarea").fill(citation.raw);
  await page.getByRole("button", { name: "预览引文" }).click();
  await page.getByRole("button", { name: "开始核验" }).click();
  const download = page.waitForEvent("download");
  await page.getByRole("button", { name: "导出" }).click();
  await page.getByRole("menuitem", { name: /BibTeX（仅已核实）/ }).click();
  const bib = await readFile(await (await download).path(), "utf8");
  expect(bib).toContain("@book{");
  expect(bib).toContain("publisher = {Cambridge University Press}");
  expect(bib).toContain("isbn = {0521405998}");
  expect(bib).toContain("edition = {2}");
});

test("long journal author lists survive the verified BibTeX export", async ({ page }) => {
  await open(page, "/verification");
  const citation = { row: 1, raw: "Example publication", title: "Example publication" };
  const authors = Array.from({ length: 16 }, (_, i) => "Alice Person" + String.fromCharCode(65 + i));
  await page.route("**/verification/preview?*", route => route.fulfill({
    json: { references: [citation], columns: [], sheets: [] },
  }));
  await mockJob(page, () => ({ rows: [{ citation, result: {
    reference: citation, verdict: "verified", model: "off", issues: [], checks: [],
    candidates: [{ title: citation.title, authors: authors.join("; "), year: "2025",
      venue: "Proceedings of the National Academy of Sciences", source: "crossref", via: "doi", differences: [] }],
  } }] }));
  await page.locator("textarea").fill(citation.raw);
  await page.getByRole("button", { name: "预览引文" }).click();
  await page.getByRole("button", { name: "开始核验" }).click();
  const download = page.waitForEvent("download");
  await page.getByRole("button", { name: "导出" }).click();
  await page.getByRole("menuitem", { name: /BibTeX（仅已核实）/ }).click();
  const bib = await readFile(await (await download).path(), "utf8");
  expect(bib).toContain("@article{");
  expect(bib).toContain(authors.join(" and "));
});

test("verified BibTeX distinguishes uppercase surnames from PubMed initials", async ({ page }) => {
  await open(page, "/verification");
  const names = [
    { authors: "Wei WANG; Mei LI; Wei Wang", source: "crossref" },
    { authors: "Smith JR", source: "pubmed" },
    { authors: "Wei WANG", source: "pubmed", field_sources: { authors: "crossref" } },
    { authors: "Smith JR", source: "crossref", field_sources: { authors: "pubmed" } },
  ];
  const references = names.map((_, index) => ({ row: index + 1, raw: "Study " + index, title: "Study " + index }));
  await page.route("**/verification/preview?*", route => route.fulfill({ json: { references, columns: [], sheets: [] } }));
  await mockJob(page, () => ({ rows: references.map((citation, index) => ({ citation, result: {
    reference: citation, verdict: "verified", model: "off", issues: [], checks: [],
    candidates: [{ ...names[index], title: citation.title, year: "2025", via: "doi", differences: [] }],
  } })) }));
  await page.locator("textarea").fill(references.map(row => row.raw).join("\n"));
  await page.getByRole("button", { name: "预览引文" }).click();
  await page.getByRole("button", { name: "开始核验" }).click();
  const download = page.waitForEvent("download");
  await page.getByRole("button", { name: "导出" }).click();
  await page.getByRole("menuitem", { name: /BibTeX（仅已核实）/ }).click();
  const bib = await readFile(await (await download).path(), "utf8");
  expect([...bib.matchAll(/author = \{([^}]+)\}/g)].map(match => match[1])).toEqual([
    "Wei WANG and Mei LI and Wei Wang", "Smith, J. R.", "Wei WANG", "Smith, J. R.",
  ]);
  expect(bib).toContain("@misc{wang2025study,");
});

test("all-entry BibTeX preserves initialled, truncated and already inverted names", async ({ page }) => {
  await open(page, "/verification");
  const references = [
    "Mindel V, Mathiassen L, Rai A", "von Hippel E, von Krogh G", "戎珂,柳卸林,魏江,等",
    "Cohen W M, Levinthal D A, et al.", "Smith, John", "Wang, J.; Li, X.", "Wei WANG",
  ].map((authors, index) => ({ row: index + 1, authors, raw: authors, title: "Study " + index }));
  await page.route("**/verification/preview?*", route => route.fulfill({ json: { references, columns: [], sheets: [] } }));
  await mockJob(page, () => ({ rows: references.map(citation => ({ citation, result: {
    reference: citation, verdict: "inconclusive", model: "off", issues: [], checks: [], candidates: [],
  } })) }));
  await page.locator("textarea").fill(references.map(row => row.raw).join("\n"));
  await page.getByRole("button", { name: "预览引文" }).click();
  await page.getByRole("button", { name: "开始核验" }).click();
  const download = page.waitForEvent("download");
  await page.getByRole("button", { name: "导出" }).click();
  await page.getByRole("menuitem", { name: /BibTeX（全部条目）/ }).click();
  const bib = await readFile(await (await download).path(), "utf8");
  expect([...bib.matchAll(/author = \{([^}]+)\}/g)].map(match => match[1])).toEqual([
    "Mindel, V. and Mathiassen, L. and Rai, A.", "von Hippel, E. and von Krogh, G.",
    "戎珂 and 柳卸林 and 魏江 and others", "Cohen, W. M. and Levinthal, D. A. and others",
    "Smith, John", "Wang, J. and Li, X.", "Wei WANG",
  ]);
});
