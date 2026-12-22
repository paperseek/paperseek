import { computed, onBeforeUnmount, ref } from "vue";
import { ApiError, json } from "../../api/client";
import type { Reference, VerificationPreview, VerificationResult } from "../../api/generated";

export const fields = ["title", "authors", "year", "venue", "doi", "arxiv", "pmid", "volume", "issue", "pages"] as const;

export interface Row {
  citation: Reference;
  result?: VerificationResult;
  error?: string;
  duplicate?: number;
}

function csvCell(value: unknown) {
  const text = String(value ?? "");
  const safe = /^[\s\u0000-\u001f]*[=+\-@＝＋－＠]/.test(text) ? "'" + text : text;
  return '"' + safe.replaceAll('"', '""') + '"';
}

function csv(rows: Row[]) {
  const lines = [["row", "raw", "verdict", "duplicate_of", ...fields, "issues", "checks", "candidate", "differences", "evidence"]];
  for (const row of rows) {
    const result = row.result;
    const reference = result?.reference || row.citation;
    const evidence = result?.candidates || [];
    lines.push([String(reference.row), reference.raw, result?.verdict || (row.error ? "error" : "pending"),
      String(row.duplicate || ""), ...fields.map(field => reference[field] || ""), result?.issues.join(", ") || "",
      result?.checks.map(check => [check.source, check.via, check.status].join("/")).join(" | ") || "",
      evidence.map(item => item.title).join(" | "), evidence.map(item => item.differences.join(", ")).join(" | "),
      evidence.map(item => item.link).join(" | ")]);
  }
  return "\uFEFF" + lines.map(line => line.map(csvCell).join(",")).join("\r\n");
}

export function download(rows: Row[], format: "csv" | "json") {
  const blob = format === "csv" ? new Blob([csv(rows)], { type: "text/csv;charset=utf-8" })
    : new Blob([JSON.stringify(rows, null, 2)], { type: "application/json" });
  const link = document.createElement("a");
  link.href = URL.createObjectURL(blob);
  link.download = "paperseek-verification." + format;
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 1000);
}

function checkError(status: number) {
  if (status === 422) return "invalidCheck";
  if (status === 429) return "throttled";
  if (status === 401 || status === 403) return "login";
  return "failedCheck";
}

export function useBatch() {
  const input = ref("");
  const file = ref<File>();
  const style = ref("auto");
  const sheet = ref(0);
  const column = ref(-1);
  const sheets = ref<string[]>([]);
  const columns = ref<string[]>([]);
  const rows = ref<Row[]>([]);
  const useModel = ref(false);
  const error = ref("");
  const importing = ref(false);
  const active = ref(-1);
  const running = computed(() => active.value !== -1);
  const completed = computed(() => rows.value.filter(row => row.result || row.error).length);
  const cache = new Map<string, VerificationResult>();
  let controller: AbortController | undefined;

  function reset() {
    rows.value = [];
    sheets.value = [];
    columns.value = [];
    column.value = -1;
    sheet.value = 0;
    error.value = "";
    cache.clear();
  }

  async function preview() {
    const body = file.value || new Blob([input.value]);
    if (!body.size || body.size > 5 * 1024 * 1024) {
      error.value = "invalid_size";
      return;
    }
    const format = file.value?.name.split(".").pop()?.toLowerCase() || "txt";
    const params = new URLSearchParams({ format, style: style.value, sheet: String(sheet.value), column: String(column.value) });
    importing.value = true;
    error.value = "";
    controller = new AbortController();
    try {
      const result = await json<VerificationPreview>("/api/v1/verification/preview?" + params, {
        method: "POST", headers: { "Content-Type": "application/octet-stream" }, body, signal: controller.signal,
      });
      sheets.value = result.sheets;
      columns.value = result.columns;
      rows.value = result.references.map(citation => ({ citation }));
      cache.clear();
    } catch (reason) {
      error.value = reason instanceof ApiError ? reason.code : "network";
      rows.value = [];
    } finally {
      importing.value = false;
    }
  }

  function pause() {
    controller?.abort();
    active.value = -1;
  }
  onBeforeUnmount(pause);

  async function run(retry = false) {
    if (running.value || importing.value) return;
    const batch = new AbortController();
    controller = batch;
    if (retry) {
      cache.clear();
      for (const row of rows.value) {
        if (row.error || row.result?.verdict === "inconclusive") {
          row.result = undefined;
          row.error = undefined;
          row.duplicate = undefined;
        }
      }
    }
    for (const [index, row] of rows.value.entries()) {
      if (row.result || row.error) continue;
      active.value = index;
      const key = JSON.stringify({ ...row.citation, row: 0, useModel: useModel.value });
      const saved = cache.get(key);
      if (saved) {
        row.duplicate = saved.reference.row;
        row.result = { ...saved, reference: { ...saved.reference, row: row.citation.row } };
        continue;
      }
      try {
        const result = await json<VerificationResult>("/api/v1/verification/check", {
          method: "POST", headers: { "Content-Type": "application/json" }, signal: batch.signal,
          body: JSON.stringify({ reference: row.citation, use_model: useModel.value }),
        });
        if (batch.signal.aborted) return;
        row.result = result;
        cache.set(key, result);
      } catch (reason) {
        if (batch.signal.aborted) return;
        row.error = reason instanceof ApiError ? checkError(reason.status) : "network";
        if (reason instanceof ApiError && [401, 403, 429].includes(reason.status)) break;
      }
    }
    active.value = -1;
  }

  return { input, file, style, sheet, column, sheets, columns, rows, useModel, error, importing, active, running,
    completed, reset, preview, pause, run };
}
