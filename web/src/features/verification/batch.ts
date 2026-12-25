import { saveDownload } from "../../api/downloads";
import { computed, onBeforeUnmount, ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import { ApiError, json } from "../../api/client";
import type { Reference, VerificationDetail, VerificationPreview, VerificationResult } from "../../api/generated";
import { loadSettings, workspaceSettings } from "../settings/store";
import { verificationApi } from "./api";
import { invalidateHistory, verificationDraft } from "../workspace/state";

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
  const lines = [["row", "raw", "verdict", "duplicate_of", ...fields, "issues", "checks", "candidate", "differences", "evidence", "web_provider", "web_checked_at", "web_sources", "candidate_year", "online_year"]];
  for (const row of rows) {
    const result = row.result;
    const reference = result?.reference || row.citation;
    const evidence = result?.candidates || [];
    lines.push([String(reference.row), reference.raw, result?.verdict || (row.error ? "error" : "pending"),
      String(row.duplicate || ""), ...fields.map(field => reference[field] || ""), result?.issues.join(", ") || "",
      result?.checks.map(check => [check.source, check.via, check.status].join("/")).join(" | ") || "",
      evidence.map(item => item.title).join(" | "), evidence.map(item => item.differences.join(", ")).join(" | "),
      evidence.map(item => item.link).join(" | "), result?.web?.provider || "", result?.web?.checked_at || "",
      result?.web?.sources.map(s => s.url + " [" + (s.fields || []).join(", ") + "]").join(" | ") || "",
      evidence.map(item => item.year).join(" | "),
      evidence.map(item => item.online_year).join(" | ")]);
  }
  return "\uFEFF" + lines.map(line => line.map(csvCell).join(",")).join("\r\n");
}

export function download(rows: Row[], format: "csv" | "json") {
  const blob = format === "csv" ? new Blob([csv(rows)], { type: "text/csv;charset=utf-8" })
    : new Blob([JSON.stringify(rows, null, 2)], { type: "application/json" });
  saveDownload({ blob, filename: "paperseek-verification." + format });
}

function checkError(status: number) {
  if (status === 422) return "invalidCheck";
  if (status === 429) return "throttled";
  if (status === 401 || status === 403) return "login";
  return "failedCheck";
}

function citationKey(citation: Reference) {
  return JSON.stringify({ ...citation, row: 0 });
}

function reuse(row: Row, result: VerificationResult) {
  row.duplicate = result.reference.row;
  row.result = { ...result, reference: { ...result.reference, row: row.citation.row } };
}

export function restoreRows(record: VerificationDetail): Row[] {
  const checked = new Map<string, VerificationResult>();
  return record.rows.map(({ citation, result }) => {
    const row: Row = { citation, result: result ?? undefined };
    const key = citationKey(citation);
    const saved = checked.get(key);
    if (result) checked.set(key, result);
    else if (saved) reuse(row, saved);
    return row;
  });
}

function needsWeb(row: Row) {
  const result = row.result;
  if (!result || result.web || row.duplicate || result.verdict === "parse_failed") return false;
  if (result.verdict === "identifier_only" && result.candidates[0]?.doi) return false;
  if (result.verdict !== "verified") return true;
  const best = result.candidates[0];
  return Boolean(best && (best.missing?.length || (!best.doi && !best.arxiv && !best.pmid)));
}

export function useBatch() {
  void loadSettings();
  const router = useRouter();
  const route = useRoute();
  const recordId = ref("");
  const loading = ref(false);
  const input = ref("");
  const file = ref<File>();
  const style = ref("auto");
  const sheet = ref(0);
  const column = ref(-1);
  const sheets = ref<string[]>([]);
  const columns = ref<string[]>([]);
  const rows = ref<Row[]>([]);
  const useModel = ref(false);
  const useWeb = ref(false);
  const error = ref("");
  const importing = ref(false);
  const active = ref(-1);
  const running = computed(() => active.value !== -1);
  const completed = computed(() => rows.value.filter(row => row.result || row.error).length);
  const eligible = computed(() => rows.value.filter(needsWeb));
  const webPending = computed(() => useWeb.value && completed.value === rows.value.length && eligible.value.length > 0);
  const paid = computed(() => Math.max(0, ...rows.value.map(row => row.result?.batch_credits || 0)));
  const webProgress = ref("");
  const cache = new Map<string, VerificationResult>();
  let controller: AbortController | undefined;

  // Remember consent only while this batch is unfinished in the current tab.
  function rememberWeb(pending: boolean) {
    try {
      const key = "verification.web." + recordId.value;
      if (pending) sessionStorage.setItem(key, "1");
      else sessionStorage.removeItem(key);
    } catch { /* Storage is optional. */ }
  }

  function reset() {
    useModel.value = useWeb.value = false;
    rows.value = [];
    sheets.value = [];
    columns.value = [];
    column.value = -1;
    sheet.value = 0;
    error.value = "";
    cache.clear();
  }

  watch([() => route.params.recordId, () => verificationDraft.reset], async ([value]) => {
    const id = String(value || "");
    if (id && id === recordId.value) return;
    pause();
    reset();
    input.value = "";
    file.value = undefined;
    importing.value = false;
    style.value = "auto";
    recordId.value = id;
    loading.value = Boolean(id);
    if (!id) return;
    const request = new AbortController();
    controller = request;
    try {
      const record = await verificationApi.get(id, request.signal);
      if (request.signal.aborted) return;
      useModel.value = record.use_model;
      try { useWeb.value = sessionStorage.getItem("verification.web." + id) === "1"; } catch { /* Leave off. */ }
      rows.value = restoreRows(record);
      for (const row of rows.value) {
        if (row.result && !row.duplicate) cache.set(citationKey(row.citation), row.result);
      }
    } catch {
      if (!request.signal.aborted) error.value = "loadFailed";
    } finally {
      if (!request.signal.aborted) loading.value = false;
    }
  }, { immediate: true });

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
    const request = new AbortController();
    controller = request;
    try {
      const result = await json<VerificationPreview>("/api/v1/verification/preview?" + params, {
        method: "POST", headers: { "Content-Type": "application/octet-stream" }, body, signal: request.signal,
      });
      if (request.signal.aborted) return;
      sheets.value = result.sheets;
      columns.value = result.columns;
      rows.value = result.references.map(citation => ({ citation }));
      cache.clear();
    } catch (reason) {
      if (request.signal.aborted) return;
      error.value = reason instanceof ApiError ? reason.code : "network";
      rows.value = [];
    } finally {
      if (!request.signal.aborted) importing.value = false;
    }
  }

  async function supplement(targets: Row[], batch: AbortController) {
    try {
      for (const [i, row] of targets.entries()) {
        if (batch.signal.aborted) return;
        active.value = rows.value.indexOf(row);
        webProgress.value = (i + 1) + " / " + targets.length;
        const result = await json<VerificationResult>("/api/v1/verification/check", {
          method: "POST", headers: { "Content-Type": "application/json" }, signal: batch.signal,
          body: JSON.stringify({ reference: row.citation, record_id: recordId.value,
            use_model: useModel.value, supplement: true }),
        });
        if (batch.signal.aborted) return;
        row.result = result;
        cache.set(citationKey(row.citation), result);
        for (const other of rows.value) if (other.duplicate === row.citation.row) reuse(other, result);
      }
    } catch (reason) {
      if (!batch.signal.aborted) error.value = reason instanceof ApiError && reason.status === 429
        ? "throttled" : "web_unavailable";
    } finally {
      if (!batch.signal.aborted) webProgress.value = "";
    }
  }

  function pause() {
    webProgress.value = "";
    controller?.abort();
    active.value = -1;
  }
  onBeforeUnmount(pause);

  async function run(retry = false) {
    if (running.value || importing.value || loading.value || !rows.value.length) return;
    const batch = new AbortController();
    controller = batch;
    error.value = "";
    if (!recordId.value) {
      importing.value = true;
      try {
        const record = await verificationApi.create(rows.value.map(row => row.citation), useModel.value, batch.signal);
        if (batch.signal.aborted) return;
        recordId.value = record.id;
        if (useWeb.value) rememberWeb(true);
        invalidateHistory("verification");
        await router.replace("/verification/" + record.id);
        if (batch.signal.aborted) return;
      } catch {
        if (!batch.signal.aborted) error.value = "saveFailed";
        return;
      } finally {
        if (!batch.signal.aborted) importing.value = false;
      }
    }
    if (retry) {
      cache.clear();
      for (const row of rows.value) {
        if (row.error || (row.result?.verdict === "inconclusive" && !row.result.web)) {
          row.result = undefined;
          row.error = undefined;
          row.duplicate = undefined;
        }
      }
    }
    for (const [index, row] of rows.value.entries()) {
      if (row.result || row.error) continue;
      active.value = index;
      const key = citationKey(row.citation);
      const saved = cache.get(key);
      if (saved) {
        reuse(row, saved);
        continue;
      }
      try {
        const result = await json<VerificationResult>("/api/v1/verification/check", {
          method: "POST", headers: { "Content-Type": "application/json" }, signal: batch.signal,
          body: JSON.stringify({ reference: row.citation, use_model: useModel.value, record_id: recordId.value }),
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
    if (batch.signal.aborted) return;
    if (webPending.value) {
      if (workspaceSettings.defaults?.search) await supplement(eligible.value, batch);
      else error.value = "web_unavailable";
    }
    if (batch.signal.aborted) return;
    if (useWeb.value && !webPending.value && completed.value === rows.value.length) {
      rememberWeb(false);
    }
    active.value = -1;
  }

  return { useWeb, webPending, paid, webProgress, input, file, style, sheet, column, sheets, columns, rows, useModel, error, importing, active, running,
    completed, reset, preview, pause, run, loading, recordId };
}
