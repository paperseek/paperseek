import { saveDownload } from "../../api/downloads";
import { computed, onScopeDispose, ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import { ApiError, json } from "../../api/client";
import type { Reference, VerificationDetail, VerificationPreview, VerificationResult } from "../../api/generated";
import { loadSettings, settingsRevision } from "../settings/store";
import { verificationApi } from "./api";
import { invalidateHistory, verificationDraft } from "../workspace/state";

const articleFields = ["title", "authors", "year", "venue", "doi", "arxiv", "pmid", "volume", "issue", "pages"] as const;
export const fields = [...articleFields, "publisher", "edition", "isbn"] as const;

function isBook(ref: Reference) {
  return Boolean((!ref.kind && ref.isbn) || (/^(?:book|monograph|专著|图书|\[m(?:\/ol)?\])$/i.test(ref.kind || "") && !ref.venue?.startsWith("//")));
}

export function editFields(ref: Reference) {
  return isBook(ref) ? fields : articleFields;
}

export interface Row {
  citation: Reference;
  result?: VerificationResult;
  error?: string;
  duplicate?: number;
}

export type VerificationOutcome = "verified" | "inconclusive" | "suspected_not_found";
export type ExportFormat = "csv" | "json" | "bibtex_verified" | "bibtex_all";

export function visibleCandidates(result: NonNullable<Row["result"]>) {
  if (result.verdict !== "inconclusive" && result.verdict !== "suspected_not_found") return result.candidates;
  return result.candidates.filter(item => item.via !== "title" || (item.similarity ?? 0) >= 0.65 || item.matches?.includes("title"));
}

export function rowOutcome({ result }: Row): VerificationOutcome | "" {
  if (!result) return "";
  if (result.verdict === "verified" || result.verdict === "identifier_only") return "verified";
  if (result.issues.some(issue => ["book_edition_unconfirmed", "book_edition_conflict", "nssd_timeout", "source_timeout", "publisher_timeout", "publisher_unavailable", "publisher_no_metadata"].includes(issue))) return "inconclusive";
  if (result.verdict === "suspected_not_found") return "suspected_not_found";
  // Saved inconclusive results can include unrelated title hits alongside a failed provider.
  if (
    result.verdict === "inconclusive" &&
    !result.reference.uncertain &&
    result.checks.some(check => check.status === "no_match" && (!result.reference.title || check.via === "title")) &&
    !result.checks.some(check => ["found", "partial", "invalid"].includes(check.status)) &&
    !visibleCandidates(result).length &&
    !result.web?.sources.some(source => source.fields?.length)
  ) {
    return "suspected_not_found";
  }
  return "inconclusive";
}

const BIBTEX_ESCAPES: Record<string, string> = {
  "\\": "\\textbackslash{}",
  "{": "\\{",
  "}": "\\}",
  "%": "\\%",
  "&": "\\&",
  "_": "\\_",
  "#": "\\#",
  "$": "\\$",
  "~": "\\~{}",
  "^": "\\^{}",
};
const BIBTEX_VERBATIM = new Set(["doi", "url", "eprint"]);
const STOP_WORDS = new Set(["a", "an", "the", "on", "of", "for", "and", "in", "to", "with", "from", "by"]);
const CONF_PATTERN = /\b(?:conference|proceedings|symposium|workshop|neurips|nips|icml|iclr|cvpr|iccv|eccv|aaai|ijcai|acl|emnlp|naacl|kdd|sigir|chi|www)\b|会议|研讨会|论文集/i;

function asciiFold(value: string): string {
  return value.normalize("NFKD").replace(/[\u0300-\u036f]/g, "").replace(/[^\x20-\x7e]/g, "");
}

function bibEscape(value: string): string {
  return value
    .replace(/\s+/g, " ")
    .trim()
    .replace(/[\\{}%&_#$~^]/g, (char) => BIBTEX_ESCAPES[char] || char);
}

function bibVerbatim(value: string): string {
  return value.replace(/[{}\s]/g, "");
}

function formatBibAuthors(raw: string, packedInitials: boolean): string {
  const normalized = raw.replace(/\s+/g, " ").trim();
  const cleaned = normalized.replace(/(?:[,，;；、]\s*|\s+)(?:等|et al\.?)$/i, "");
  if (!cleaned) return "";
  const names = cleaned.split(/\s*[;；、]\s*|\s+(?:and|&)\s+/i).filter(Boolean).flatMap(group => {
    const parts = group.split(/\s*[,，]\s*/).filter(Boolean);
    // A comma can also separate a single author's family and given names.
    return parts.every(part => /^[\u3400-\u9fff·]{2,}$/.test(part) || /\S\s+\S/.test(part)) ? parts : [group];
  });
  const authors = names.map(name => {
    const match = name.match(/^([^,，]+?)\s+((?:[A-Z]\.?\s*){1,4})$/);
    // Crossref can supply a capitalized family name ("Wei WANG"). Only expand
    // undelimited initials when the source is known to put the family name first.
    if (!match || (!packedInitials && /^[A-Z]{2,4}$/.test(match[2]))) return name;
    return match[1] + ", " + [...match[2].replace(/[.\s]/g, "")].map(letter => letter + ".").join(" ");
  });
  if (cleaned !== normalized) authors.push("others");
  return authors.join(" and ");
}

function formatBibPages(raw: string): string {
  const cleaned = raw.replace(/\s+/g, " ").trim();
  if (!cleaned || cleaned.includes("--")) return cleaned;
  return cleaned.replace(/([A-Za-z0-9])\s*[-–—]+\s*([A-Za-z0-9])/g, "$1--$2");
}

function makeBibKey(authors: string, year: string, title: string, rowNumber: number, used: Set<string>): string {
  const firstAuthor = authors.split(" and ")[0] || "";
  const family = firstAuthor.includes(",")
    ? firstAuthor.split(",")[0]
    : (firstAuthor.trim().split(/\s+/).pop() || "");
  const yearDigits = year.match(/\b(1[89]\d{2}|20\d{2})\b/)?.[1] || "";
  const titleWord = (asciiFold(title).match(/[A-Za-z0-9]+/g) || [])
    .find(word => !STOP_WORDS.has(word.toLowerCase())) || "";
  let base = asciiFold(family).replace(/[^A-Za-z0-9]/g, "").toLowerCase() + yearDigits + titleWord.toLowerCase();
  if (!base || /^\d+$/.test(base)) {
    base = `paperseek${rowNumber}${yearDigits}`;
  }
  let key = base;
  let suffix = 0;
  while (used.has(key)) {
    suffix++;
    const letter = "abcdefghijklmnopqrstuvwxyz"[(suffix - 1) % 26];
    key = base + letter.repeat(1 + Math.floor((suffix - 1) / 26));
  }
  used.add(key);
  return key;
}

export function toBibtex(rows: Row[], verifiedOnly: boolean): string {
  const target = verifiedOnly ? rows.filter(row => rowOutcome(row) === "verified") : rows;
  const used = new Set<string>();
  const entries: string[] = [];

  for (const row of target) {
    const outcome = rowOutcome(row);
    const verified = outcome === "verified" && Boolean(row.result);
    const ref = row.result?.reference || row.citation;
    const top = verified ? row.result?.candidates[0] : undefined;

    const pick = (field: typeof fields[number]): string => {
      if (verified && top) {
        if (field === "pages") {
          if (top.pages && !(top.missing?.includes("last_page") && ref.pages)) return String(top.pages);
          return String(ref.pages || top.pages || "");
        }
        if (!top.missing?.includes(field) && top[field]) return String(top[field]);
      }
      return String(ref[field] || (verified ? top?.[field] : "") || "");
    };

    const title = pick("title") || (!verified ? ref.raw : "");
    const fromRecord = top?.authors && !top.missing?.includes("authors");
    const packedInitials = fromRecord
      ? (top.field_sources?.authors || top.source) === "pubmed"
      : ref.style === "vancouver" || ref.style === "ama";
    const authors = formatBibAuthors(pick("authors"), packedInitials);
    const year = pick("year");
    const venue = pick("venue");
    const volume = pick("volume");
    const issue = pick("issue");
    const pages = formatBibPages(pick("pages"));
    const doi = pick("doi");
    const arxiv = pick("arxiv");
    const pmid = pick("pmid");
    const link = verified && top?.link && (!doi || !top.link.includes("doi.org/")) ? top.link : "";

    const isPreprint = Boolean(arxiv) && (!venue || /^arxiv\b/i.test(venue.trim()));
    const kind = top?.work_type;
    const conference = kind === "proceedings-article" || (kind !== "journal-article"
      && !/^proceedings of (?:the )?(?:national academy of sciences|royal society)\b/i.test(venue)
      && CONF_PATTERN.test(venue));
    const book = isBook(ref);
    const entryType = book ? "book" : isPreprint ? "misc" : venue ? (conference ? "inproceedings" : "article") : "misc";
    const venueField = entryType === "inproceedings" ? "booktitle" : entryType === "article" ? "journal" : "howpublished";

    let note = "";
    if (!verified) {
      if (row.error) note = "PaperSeek: Check failed";
      else if (!row.result) note = "PaperSeek: Pending verification";
      else if (outcome === "suspected_not_found") note = "PaperSeek: No match";
      else {
        const diffs = visibleCandidates(row.result)[0]?.differences?.filter(Boolean) || [];
        note = diffs.length ? `PaperSeek: Needs review (differs: ${diffs.join(", ")})` : "PaperSeek: Needs review";
      }
    }

    const recordFields: Array<[string, string]> = [
      ["title", title],
      ["author", authors],
      ["year", year],
      [venueField, isPreprint || book ? "" : venue],
      ["publisher", book ? pick("publisher") : ""],
      ["edition", book ? ref.edition || "" : ""],
      ["isbn", book ? ref.isbn || "" : ""],
      ["volume", volume],
      ["number", issue],
      ["pages", pages],
      ["doi", doi],
      ["eprint", arxiv],
      ["archiveprefix", arxiv ? "arXiv" : ""],
      ["pmid", pmid],
      ["url", link],
      ["note", note],
    ];

    const body = recordFields
      .filter(([, value]) => value && value.trim())
      .map(([key, value]) => `  ${key} = {${BIBTEX_VERBATIM.has(key) ? bibVerbatim(value) : bibEscape(value)}}`)
      .join(",\n");
    const citeKey = makeBibKey(authors, year, title, ref.row, used);
    entries.push(body ? `@${entryType}{${citeKey},\n${body}\n}` : `@${entryType}{${citeKey}\n}`);
  }

  return entries.length ? entries.join("\n\n") + "\n" : "";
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

export function download(rows: Row[], format: ExportFormat) {
  if (format === "bibtex_verified" || format === "bibtex_all") {
    const verifiedOnly = format === "bibtex_verified";
    const blob = new Blob([toBibtex(rows, verifiedOnly)], { type: "application/x-bibtex;charset=utf-8" });
    saveDownload({ blob, filename: verifiedOnly ? "paperseek-verified.bib" : "paperseek-verification.bib" });
    return;
  }
  const blob = format === "csv" ? new Blob([csv(rows)], { type: "text/csv;charset=utf-8" })
    : new Blob([JSON.stringify(rows, null, 2)], { type: "application/json" });
  saveDownload({ blob, filename: "paperseek-verification." + format });
}

function citationKey(citation: Reference) {
  return JSON.stringify({ ...citation, row: 0 });
}

export function restoreRows(record: VerificationDetail): Row[] {
  // Older batches only saved the successful row, which could follow an earlier failure.
  const checked = new Map<string, VerificationResult>();
  for (const { citation, result } of record.rows) {
    const key = citationKey(citation);
    if (result && !checked.has(key)) checked.set(key, result);
  }
  return record.rows.map(({ citation, result }) => {
    const row: Row = { citation, result: result ?? undefined };
    const saved = checked.get(citationKey(citation));
    if (saved && saved.reference.row !== citation.row) {
      row.duplicate = saved.reference.row;
      row.result ??= { ...saved, reference: { ...saved.reference, row: citation.row } };
    }
    return row;
  });
}

// An unsubmitted import survives a detour to settings, never a workspace change.
let draft: { generation: number; reset: number; input: string; file?: File; style: string; sheet: number; column: number;
  sheets: string[]; columns: string[]; rows: Row[]; useModel: boolean; useWeb: boolean } | undefined;

export function useBatch(fixedParallel = false) {
  const mode = ref("parallel");
  if (!fixedParallel) {
    const key = "paperseek.verification.mode";
    try {
      if (localStorage.getItem(key) === "serial") mode.value = "serial";
    } catch { /* Storage disabled. */ }
    watch(mode, value => {
      try { localStorage.setItem(key, value); } catch { /* Storage disabled. */ }
    });
  }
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
  const activeRows = ref<number[]>([]);
  const running = ref(false);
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
    activeRows.value = [];
    running.value = false;
    webProgress.value = "";
    webPending.value = false;
  }
  const generation = settingsRevision();
  let retryOnConfirmation = false;
  onScopeDispose(() => {
    detach();
    if (recordId.value || generation !== settingsRevision()) return;
    draft = { generation, reset: verificationDraft.reset, input: input.value, file: file.value, style: style.value,
      sheet: sheet.value, column: column.value, sheets: sheets.value, columns: columns.value,
      rows: rows.value, useModel: useModel.value, useWeb: useWeb.value };
  });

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
        if (!row.result && progress?.failed?.includes(row.citation.row)) row.error = "failedCheck";
      }
      running.value = Boolean(progress?.running);
      activeRows.value = progress?.active_rows ?? (progress?.active ? [progress.active] : []);
      webProgress.value = progress?.running && progress.web_total ? progress.web_current + " / " + progress.web_total : "";
      webPending.value = Boolean(progress?.web_total || progress?.web_current);
      error.value = progress?.error || "";
    } catch (reason) {
      if (signal.aborted) return;
      if (reason instanceof ApiError && [401, 403, 404].includes(reason.status)) {
        rows.value = [];
        running.value = false;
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
    const saved = draft;
    draft = undefined;
    retryOnConfirmation = false;
    if (!id) {
      if (saved && saved.generation === generation && saved.reset === verificationDraft.reset) {
        input.value = saved.input;
        file.value = saved.file;
        style.value = saved.style;
        sheet.value = saved.sheet;
        column.value = saved.column;
        sheets.value = saved.sheets;
        columns.value = saved.columns;
        rows.value = saved.rows;
        useModel.value = saved.useModel;
        useWeb.value = saved.useWeb;
      }
      return;
    }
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
    if (confirmChange) retry = retryOnConfirmation;
    else retryOnConfirmation = retry;
    error.value = "";
    try {
      const record = await verificationApi.run({
        references: rows.value.map(row => row.citation), record_id: recordId.value || null,
        ...(!fixedParallel && mode.value === "serial" ? { serial: true } : {}),
        use_model: useModel.value, use_web: useWeb.value, retry, confirm_web_change: confirmChange,
      });
      invalidateHistory("verification");
      if (signal.aborted) return;
      if (!recordId.value) {
        recordId.value = record.id;
        await router.replace("/verification/" + record.id);
      }
      if (signal.aborted) return;
      running.value = true;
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

  return { useWeb, webPending, paid, webProgress, input, file, style, sheet, column, sheets, columns, rows, useModel, error, importing, mode, activeRows, running,
    completed, reset, preview, pause, run, loading, recordId };
}
