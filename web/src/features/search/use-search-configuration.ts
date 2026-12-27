import type { Ref } from "vue";
import type { RunDetail, SearchSubmission, SourceDescriptor } from "../../api/types";
import { workspaceSettings } from "../settings/store";
import { applyDefaults, clearSearchAttachment, searchDraft, type PreRankingMode } from "./search-draft";

/** The submission built from the draft: saved connections are resolved by the server. */
export function useSearchConfiguration(sources: Ref<SourceDescriptor[]>) {
  const form = searchDraft;

  function configurationPayload(): Omit<SearchSubmission, "question"> {
    const source = sources.value.find((item) => item.id === form.source);
    const filter = source?.capabilities.filter;
    const defaults = workspaceSettings.defaults;
    const mode = form.preRankingMode;
    return {
      source: form.source,
      search_budget: form.searchBudget === "auto" ? "fast" : form.searchBudget,
      field_ids: filter?.mode === "native" ? form.fieldIds : [],
      field_hint: filter?.mode === "text" ? form.fieldHint : "",
      citation_enabled: Boolean(source?.capabilities.citation_expansion) && form.citationEnabled,
      ...(form.referenceContext
        ? {
            reference_context: form.referenceContext,
            reference_filename: form.referenceFilename || "attachment",
            reference_page_count: form.referencePageCount,
            reference_total_pages: form.referenceTotalPages,
            reference_truncated: form.referenceTruncated,
            reference_warnings: form.referenceWarnings,
          }
        : {}),
      retrieval: { mode },
      connections: {
        llm: form.llmConnection,
        embedding: mode === "embedding_rerank" ? defaults?.embedding || "" : "",
        reranker: mode === "embedding_rerank" ? defaults?.reranker || "" : "",
        decision: mode === "decision" ? defaults?.decision || "" : "",
      },
    };
  }

  // "Edit and run again" copies the public configuration; the model stays the saved choice.
  function restoreRun(run: RunDetail | null): void {
    // Apply defaults first so the create page does not overwrite the restored values.
    if (!form.defaultsApplied && workspaceSettings.defaults) applyDefaults(workspaceSettings.defaults);
    const snap = run?.config_snapshot || {};
    if (run?.question) form.question = run.question;
    if (typeof snap.reference_context === "string" && snap.reference_context) {
      form.referenceContext = snap.reference_context;
      form.referenceFilename = typeof snap.reference_filename === "string" && snap.reference_filename ? snap.reference_filename : "attachment";
      form.referenceFormat = form.referenceFilename.includes(".") ? form.referenceFilename.split(".").pop()!.toLowerCase() : "";
      form.referencePageCount = snap.reference_page_count ?? null;
      form.referenceTotalPages = snap.reference_total_pages ?? null;
      form.referenceTruncated = Boolean(snap.reference_truncated);
      form.referenceWarnings = snap.reference_warnings || [];
      form.referenceConfirmed = false;
    } else {
      clearSearchAttachment();
    }
    if (run?.source && sources.value.some((source) => source.id === run.source)) form.source = run.source;
    if (typeof snap.search_budget === "string" && ["fast", "medium", "high", "max"].includes(snap.search_budget))
      form.searchBudget = snap.search_budget as typeof form.searchBudget;
    if (Array.isArray(snap.field_ids)) form.fieldIds = snap.field_ids.map(String);
    if (typeof snap.field_hint === "string") form.fieldHint = snap.field_hint;
    if (typeof snap.citation_enabled === "boolean") form.citationEnabled = snap.citation_enabled;
    const mode = snap.retrieval?.mode;
    if (mode && ["local_fusion", "embedding_rerank", "decision"].includes(mode)) form.preRankingMode = mode as PreRankingMode;
  }

  return { form, configurationPayload, restoreRun };
}
