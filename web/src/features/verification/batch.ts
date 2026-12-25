import { saveDownload } from "../../api/downloads";
import { computed, onBeforeUnmount, ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import { ApiError, json } from "../../api/client";
import type { Reference, VerificationDetail, VerificationPreview, VerificationResult } from "../../api/generated";
import { loadSettings } from "../settings/store";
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
  const lines = [["row", "raw", "verdict", "duplicate_of", ...fields, "issues", "checks", "candidate", "differences", "evidence", "web_provider", "web_checked_at", "web_sources", "candidate_year", "online_year", "doi_checks"]];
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
      evidence.map(item => item.online_year).join(" | "),
      result?.doi_checks?.map(d => [d.origin, d.doi, d.status, d.publisher ?? ""].join(":")).join(" | ") || ""]);
  }
  return "\uFEFF" + lines.map(line => line.map(csvCell).join(",")).join("\r\n");
}

export function download(rows: Row[], format: "csv" | "json") {
  const blob = format === "csv" ? new Blob([csv(rows)], { type: "text/csv;charset=utf-8" })
    : new Blob([JSON.stringify(rows, null, 2)], { type: "application/json" });
  saveDownload({ blob, filename: "paperseek-verification." + format });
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
  const webPending = ref(false);
  const paid = computed(() => Math.max(0, ...rows.value.map(row => row.result?.batch_credits || 0)));
  const webProgress = ref("");
  let controller: AbortController | undefined;
  let timer: ReturnType<typeof setTimeout> | undefined;

  // Leaving this view only stops observation. The server owns the batch.
  function detach() {
    clearTimeout(timer);
    controller?.abort();
    active.value = -1;
    webProgress.value = "";
    webPending.value = false;
  }
  onBeforeUnmount(detach);

  async function refresh(id: string, signal: AbortSignal) {
    if (signal.aborted) return;
    try {
      const record = await verificationApi.get(id, signal);
      if (signal.aborted) return;
      const progress = record.progress;
      useModel.value = record.use_model;
      useWeb.value = Boolean(progress?.use_web);
      rows.value = restoreRows(record);
      for (const row of rows.value) {
        if (progress?.failed?.includes(row.citation.row)) row.error = "failedCheck";
      }
      active.value = progress?.running ? Math.max(0, rows.value.findIndex(r => r.citation.row === progress.active)) : -1;
      webProgress.value = progress?.running && progress.web_current ? progress.web_current + " / " + progress.web_total : "";
      webPending.value = Boolean(progress?.web_current);
      error.value = progress?.error || "";
    } catch (reason) {
      if (signal.aborted) return;
      if (reason instanceof ApiError && [401, 403, 404].includes(reason.status)) {
        rows.value = [];
        active.value = -1;
      }
      error.value = "loadFailed";
    } finally {
      if (!signal.aborted) {
        loading.value = false;
        if (running.value) timer = setTimeout(() => refresh(id, signal), 2000);
      }
    }
  }

  function reset() {
    useModel.value = useWeb.value = false;
    rows.value = [];
    sheets.value = [];
    columns.value = [];
    column.value = -1;
    sheet.value = 0;
    error.value = "";
  }

  watch([() => route.params.recordId, () => verificationDraft.reset], async ([value]) => {
    const id = String(value || "");
    if (id && id === recordId.value) return;
    detach();
    reset();
    input.value = "";
    file.value = undefined;
    importing.value = false;
    style.value = "auto";
    recordId.value = id;
    loading.value = Boolean(id);
    if (!id) return;
    controller = new AbortController();
    await refresh(id, controller.signal);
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
    } catch (reason) {
      if (request.signal.aborted) return;
      error.value = reason instanceof ApiError ? reason.code : "network";
      rows.value = [];
    } finally {
      if (!request.signal.aborted) importing.value = false;
    }
  }

  async function pause() {
    if (!controller || !running.value) return;
    const { signal } = controller;
    try {
      await verificationApi.pause(recordId.value);
      if (signal.aborted) return;
      detach();
      controller = new AbortController();
      await refresh(recordId.value, controller.signal);
    } catch {
      if (!signal.aborted) error.value = "network";
    }
  }

  async function run(retry = false) {
    if (running.value || importing.value || loading.value || !rows.value.length) return;
    detach();
    controller = new AbortController();
    const { signal } = controller;
    importing.value = true;
    const confirmChange = useWeb.value && error.value === "web_changed";
    error.value = "";
    try {
      const record = await verificationApi.run({
        references: rows.value.map(row => row.citation), record_id: recordId.value || null,
        use_model: useModel.value, use_web: useWeb.value, retry, confirm_web_change: confirmChange,
      });
      invalidateHistory("verification");
      if (signal.aborted) return;
      if (!recordId.value) {
        recordId.value = record.id;
        await router.replace("/verification/" + record.id);
      }
      if (signal.aborted) return;
      active.value = 0;
      await refresh(record.id, signal);
    } catch (reason) {
      if (signal.aborted) return;
      if (reason instanceof ApiError && ["web_changed", "web_unavailable"].includes(reason.code)) {
        error.value = reason.code;
      } else error.value = reason instanceof ApiError && reason.status === 429 ? "throttled" : "saveFailed";
    } finally {
      if (!signal.aborted) importing.value = false;
    }
  }

  return { useWeb, webPending, paid, webProgress, input, file, style, sheet, column, sheets, columns, rows, useModel, error, importing, active, running,
    completed, reset, preview, pause, run, loading, recordId };
}
