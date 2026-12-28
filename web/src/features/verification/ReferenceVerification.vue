<script setup lang="ts">
import { computed, ref, watch, watchEffect } from "vue";
import { useUi } from "../../locales/ui";
import { setHeader } from "../workspace/state";
import { workspaceSettings } from "../settings/store";
import Icon from "../../components/Icon.vue";
import UiMenu from "../../components/UiMenu.vue";
import UiSelect from "../../components/UiSelect.vue";
import VerificationSources from "./VerificationSources.vue";
import { download, fields, rowOutcome, visibleCandidates, useBatch, type Row } from "./batch";
import { useVerificationMessages, useVerificationSource } from "./messages";

const props = withDefaults(defineProps<{ maxRows?: number; metered?: boolean; fixedParallel?: boolean }>(), { maxRows: 500 });
const emit = defineEmits<{ credits: [] }>();
const u = useUi();
const translate = useVerificationMessages();
const message = (key: string, n?: number | string) => ["limit", "invalid_count"].includes(key)
  ? translate(key).replace("500", String(props.maxRows)) : translate(key, n);
const sourceName = useVerificationSource();
watchEffect(() => setHeader(u("verification")));
const { useWeb, webPending, paid, webProgress, input, file, style, sheet, column, sheets, columns, rows, useModel, error, importing, mode, activeRows, running,
  completed, reset, preview, pause, run, recordId, loading } = useBatch(props.fixedParallel);
const modeOptions = computed(() => [
  { value: "parallel", label: message("parallel") },
  { value: "serial", label: message("serial") },
]);
const filter = ref("");
const searchReady = computed(() => Boolean(workspaceSettings.defaults?.search));
const estimate = computed(() => useWeb.value ? 3 : useModel.value ? 2 : 1);
const page = ref(1);
const pageSize = 25;
const dragging = ref(false);
const openRows = ref(new Set<number>());
const retryable = computed(() => rows.value.some(row => row.error || row.result?.verdict === "inconclusive"));
const started = computed(() => Boolean(recordId.value));
const styleOptions = computed(() => [
  { value: "auto", label: message("autoDetect") },
  { value: "apa", label: "APA" },
  { value: "mla", label: "MLA" },
  { value: "chicago", label: "Chicago" },
  { value: "gb", label: "GB/T 7714" },
  { value: "vancouver", label: "Vancouver" },
  { value: "ama", label: "AMA" },
]);
const sheetOptions = computed(() => sheets.value.map((name, index) => ({ value: index, label: name })));
const columnOptions = computed(() => [
  { value: -1, label: message("autoColumn") },
  ...columns.value.map((name, index) => ({ value: index, label: `${index + 1} · ${name}` })),
]);
function selectSheet(value: number) {
  if (sheet.value === value) return;
  sheet.value = value;
  column.value = -1;
  void preview();
}
function selectColumn(value: number) {
  if (column.value === value) return;
  column.value = value;
  void preview();
}
function modelNotes(result: NonNullable<Row["result"]>) {
  const notes = [];
  const parsing = result.parsing_model ?? result.model;
  if (parsing !== "off") notes.push(message("model_" + parsing));
  if (result.wording_model === "unavailable" && parsing !== "unavailable") notes.push(message("model_unavailable"));
  if (result.wording_model === "fallback") notes.push(message("wording_fallback"));
  if (result.wording_model === "assisted" && !result.issues.includes("model_matched")) notes.push(message("wording_assisted"));
  return notes;
}
const outcome = rowOutcome;
const candidates = visibleCandidates;
function diffHint(row: Row): string {
  if (!row.result || outcome(row) !== "inconclusive") return "";
  const top = candidates(row.result)[0];
  if (top?.differences?.length) {
    return message("diffSummary", top.differences.map(field => message(field)).join(u("listSep")));
  }
  if (row.result.verdict === "parse_failed") return message("parse_failed");
  if (row.result.issues.includes("secondary_citation")) return message("secondaryShort");
  if (row.result.issues.includes("ambiguous")) return message("ambiguous");
  return "";
}
function note(row: Row) {
  if (row.error) return "error";
  if (row.result) return row.result.verdict;
  return activeRows.value.includes(row.citation.row) ? "checking" : "pending";
}
const counts = computed(() => {
  const totals = { verified: 0, inconclusive: 0, suspected_not_found: 0 };
  for (const row of rows.value) {
    const key = outcome(row);
    if (key) totals[key]++;
  }
  return totals;
});
const filters = computed(() => [
  { value: "", label: message("all") + " (" + rows.value.length + ")", disabled: false },
  ...Object.entries(counts.value).map(([value, count]) => ({ value, label: message(value) + " (" + count + ")", disabled: !count })),
]);
const filtered = computed(() => filter.value ? rows.value.filter(row => outcome(row) === filter.value) : rows.value);
const lastPage = computed(() => Math.max(1, Math.ceil(filtered.value.length / pageSize)));
const visible = computed(() => filtered.value.slice((page.value - 1) * pageSize, page.value * pageSize));
const rowKey = (row: Row) => rows.value.indexOf(row);
const attentionKeys = computed(() => visible.value
  .filter(row => Boolean(row.error) || outcome(row) === "inconclusive" || outcome(row) === "suspected_not_found")
  .map(rowKey));
const anyVisibleOpen = computed(() => visible.value.some(row => openRows.value.has(rowKey(row))));
const allAttentionOpen = computed(() => attentionKeys.value.length > 0 && attentionKeys.value.every(key => openRows.value.has(key)));
function onRowToggle(key: number, event: Event) {
  const isOpen = (event.currentTarget as HTMLDetailsElement).open;
  if (isOpen === openRows.value.has(key)) return;
  const next = new Set(openRows.value);
  if (isOpen) next.add(key);
  else next.delete(key);
  openRows.value = next;
}
function toggleAttentionRows() {
  const next = new Set(openRows.value);
  if (allAttentionOpen.value || (!attentionKeys.value.length && anyVisibleOpen.value)) {
    for (const row of visible.value) next.delete(rowKey(row));
  } else {
    for (const key of attentionKeys.value) next.add(key);
  }
  openRows.value = next;
}
watch([filter, recordId], () => { page.value = 1; });
watch(recordId, () => { openRows.value = new Set(); });
watch(() => rows.value.length, (len) => { if (!len) openRows.value = new Set(); });
watch(paid, value => { if (props.metered && value) emit("credits"); });
watch(lastPage, limit => { page.value = Math.min(page.value, limit); });
watch(filters, options => { if (options.some(o => o.value === filter.value && o.disabled)) filter.value = ""; });

function acceptFile(picked: File | undefined) {
  if (!picked || importing.value) return;
  file.value = picked;
  reset();
}
function chooseFile(event: Event) {
  const picker = event.target as HTMLInputElement;
  acceptFile(picker.files?.[0]);
  picker.value = "";  // Lets the same file be chosen again after it is removed.
}
function onDragOver(event: DragEvent) {
  if (importing.value || !event.dataTransfer?.types.includes("Files")) return;
  event.preventDefault();
  dragging.value = true;
}
function onDragLeave(event: DragEvent) {
  const current = event.currentTarget as HTMLElement | null;
  if (current && event.relatedTarget instanceof Node && current.contains(event.relatedTarget)) return;
  dragging.value = false;
}
function onDrop(event: DragEvent) {
  event.preventDefault();
  dragging.value = false;
  acceptFile(event.dataTransfer?.files?.[0]);
}
function edit(row: Row) {
  row.citation.uncertain = false;
  row.result = undefined;
  row.duplicate = undefined;
  row.error = undefined;
}
</script>

<template>
  <main class="page verification" :class="{ create: !recordId && !rows.length }">
    <p v-if="loading" role="status">{{ message("loading") }}</p>
    <p v-else-if="recordId && !rows.length" role="alert">{{ message("loadFailed") }}</p>
    <form v-else-if="!rows.length" class="card create-card" @submit.prevent="preview" @dragover="onDragOver" @dragleave="onDragLeave" @drop="onDrop">
      <div class="ch">
        <h2>{{ message('importTitle') }}</h2>
      </div>
      <div class="cc">
        <div class="field">
          <span class="label">{{ message('style') }}</span>
          <UiSelect v-model="style" :label="message('style')" :options="styleOptions" :disabled="importing" />
        </div>
        <label v-if="!file" class="field">
          <span class="label">{{ message('paste') }}</span>
          <textarea v-model="input" class="input textarea" rows="7" :disabled="importing"
            placeholder="LeCun, Y., Bengio, Y., & Hinton, G. (2015). Deep learning. Nature, 521, 436–444. https://doi.org/10.1038/nature14539&#10;arXiv:1706.03762"></textarea>
        </label>
        <div class="field">
          <div class="dropzone" :class="{ active: dragging }">
            <div class="row">
              <label class="file-picker btn btn-outline btn-sm">
                <Icon name="upload" />{{ message('file') }}
                <input type="file" :disabled="importing" accept=".bib,.bibtex,.ris,.xlsx,.csv,.tsv,.txt" @change="chooseFile" />
              </label>
              <template v-if="file">
                <span class="medium">{{ file.name }}</span>
                <button class="btn btn-ghost btn-sm" type="button" :disabled="importing" @click="file = undefined">{{ message('remove') }}</button>
              </template>
              <span v-else class="muted">{{ message('dropHint') }} · BibTeX · Excel (.xlsx) · CSV · TSV · RIS · TXT</span>
            </div>
          </div>
          <p class="help">{{ message('limit') }}</p>
        </div>
        <p v-if="error" class="failure" role="alert">{{ message(error) }}</p>
      </div>
      <div class="cf">
        <span class="muted">{{ message('identifiers') }}</span>
        <button class="btn" :disabled="importing || (!file && !input.trim())">{{ importing ? (message('parsing')) : (message('previewAction')) }}</button>
      </div>
    </form>
    <template v-else>
      <section class="card c overview">
        <div class="card-header">
          <div>
            <h2 v-if="started" class="card-title" aria-live="polite">{{ message('checked') }} {{ completed }} / {{ rows.length }}</h2>
            <template v-else>
              <h2 class="card-title">{{ message('preview') }} ({{ rows.length }})</h2>
              <p class="card-desc">{{ message('editHint') }}</p>
            </template>
          </div>
          <div class="row">
            <button v-if="!started" class="btn btn-ghost btn-sm" :disabled="importing" @click="reset">{{ message('back') }}</button>
            <RouterLink v-else-if="!running" class="btn btn-ghost btn-sm" to="/verification">{{ u('newVerification') }}</RouterLink>
            <UiMenu v-if="completed" :label="u('export')" trigger-class="btn btn-outline btn-sm" align="end" :min-width="228">
              <template #trigger><Icon name="download" />{{ u('export') }}<Icon name="chevron-down" /></template>
              <button class="opt" role="menuitem" data-menu-item type="button" :disabled="!counts.verified" @click="download(rows, 'bibtex_verified')">
                <span class="grow">{{ message('exportBibVerified') }}</span><span class="xs muted num">{{ counts.verified }}</span>
              </button>
              <button class="opt" role="menuitem" data-menu-item type="button" @click="download(rows, 'bibtex_all')">
                <span class="grow">{{ message('exportBibAll') }}</span><span class="xs muted num">{{ rows.length }}</span>
              </button>
              <div class="opt-sep" role="separator"></div>
              <button class="opt" role="menuitem" data-menu-item type="button" @click="download(rows, 'csv')">{{ message('exportCsv') }}</button>
              <button class="opt" role="menuitem" data-menu-item type="button" @click="download(rows, 'json')">{{ message('exportJson') }}</button>
            </UiMenu>
          </div>
        </div>
        <div v-if="started" class="card-content stack">
          <div class="segments" role="progressbar" :aria-label="message('checked')" :aria-valuenow="completed"
               :aria-valuemax="rows.length" :aria-valuetext="filters.slice(1).map(item => item.label).join(' · ')">
            <span v-for="(count, key) in counts" :key="key" :class="key"
                  :style="{ width: (count / rows.length * 100) + '%' }"></span>
          </div>
          <div class="row spread">
            <div class="legend" role="group" :aria-label="message('filter')">
              <button
                v-for="(count, key) in counts"
                :key="key"
                type="button"
                class="legend-pill"
                :class="{ active: filter === key }"
                :disabled="!count"
                :aria-pressed="filter === key"
                @click="filter = filter === key ? '' : key"
              >
                <i :class="key"></i>{{ message(key) }} {{ count }}
              </button>
            </div>
            <button
              v-if="attentionKeys.length || anyVisibleOpen"
              type="button"
              class="btn btn-ghost btn-sm attention-toggle"
              @click="toggleAttentionRows"
            >
              {{ allAttentionOpen || (!attentionKeys.length && anyVisibleOpen) ? message('collapseAll') : message('expandReview') }}
            </button>
          </div>
          <p v-if="webProgress" role="status">{{ message("webProgress") }} {{ webProgress }}</p>
          <p v-if="running" class="help">{{ message("background") }}</p>
        </div>
        <div v-if="!started && columns.length" class="card-content row" style="align-items: flex-end">
          <div v-if="sheets.length" class="field" style="flex: 1 1 180px">
            <span class="label">{{ message('sheet') }}</span>
            <UiSelect :model-value="sheet" :label="message('sheet')" :options="sheetOptions" :disabled="importing" @update:model-value="selectSheet" />
          </div>
          <div class="field" style="flex: 2 1 240px">
            <span class="label">{{ message('column') }}</span>
            <UiSelect :model-value="column" :label="message('column')" :options="columnOptions" :disabled="importing" @update:model-value="selectColumn" />
          </div>
        </div>
        <div v-if="!started" class="card-footer spread">
          <div class="row options">
            <UiSelect v-if="!fixedParallel" v-model="mode" :label="message('mode')" :options="modeOptions" size="sm" inline :disabled="importing" />
            <label class="cb">
              <input v-model="useModel" type="checkbox" :disabled="importing" />
              <span class="box"><Icon name="check" /></span>{{ message("useModel") }}
            </label>
            <label class="cb">
              <input v-model="useWeb" type="checkbox" :disabled="importing || !searchReady" />
              <span class="box"><Icon name="check" /></span>{{ message("useWeb") }}
            </label>
            <RouterLink v-if="!searchReady" class="help" to="/settings/models?task=verify">{{ message("configureWeb") }} ↗</RouterLink>
          </div>
          <div class="row actions">
            <span v-if="metered" class="muted" aria-live="polite">{{ message("estimate", estimate) }}</span>
            <button class="btn" :disabled="importing" @click="run()">{{ message("run") }}</button>
          </div>
          <p v-if="useWeb" class="help">{{ message("privacy") }}</p>
        </div>
        <div v-else class="card-footer spread">
          <UiSelect v-model="filter" :label="message('filter')" :options="filters" size="sm" inline />
          <div class="row actions">
            <span v-if="metered && paid" class="muted">{{ message("spent", paid) }}</span>
            <template v-if="!running && (completed < rows.length || webPending || retryable)">
              <UiSelect v-if="!fixedParallel" v-model="mode" :label="message('mode')" :options="modeOptions" size="sm" inline :disabled="importing" />
              <label class="cb">
                <input v-model="useWeb" type="checkbox" :disabled="importing || (!searchReady && !useWeb)" />
                <span class="box"><Icon name="check" /></span>{{ message("useWeb") }}
              </label>
              <RouterLink v-if="!searchReady || error === 'web_changed'" class="help" to="/settings/models?task=verify">{{ message("configureWeb") }} ↗</RouterLink>
              <span v-if="metered && useWeb && paid < 3" class="muted">{{ message("estimate", 3) }}</span>
            </template>
            <button v-if="running" class="btn btn-outline" @click="pause">{{ message('pause') }}</button>
            <button v-else-if="useWeb && error === 'web_changed'" class="btn" :disabled="importing || !searchReady" @click="run()">{{ message('confirmWebChange') }}</button>
            <button v-else-if="completed < rows.length || webPending" class="btn" :disabled="importing" @click="run()">{{ message('resume') }}</button>
            <button v-else-if="retryable" class="btn btn-outline" :disabled="importing" @click="run(true)">{{ message('retry') }}</button>
          </div>
          <p v-if="!running && useWeb" class="help">{{ message("privacy") }}</p>
        </div>
        <p v-if="error" class="card-content failure" role="alert">{{ message(error) }}</p>
      </section>
      <section class="entries">
        <details v-for="row in visible" :key="rowKey(row)" class="entry" :open="openRows.has(rowKey(row))" @toggle="onRowToggle(rowKey(row), $event)">
          <summary>
            <span class="muted num">#{{ row.citation.row }}</span>
            <span class="headline-col">
              <span class="headline">{{ row.result?.reference.title || row.citation.title || row.citation.raw }}</span>
              <small v-if="diffHint(row)" class="diff-hint muted">{{ diffHint(row) }}</small>
            </span>
            <span v-if="outcome(row)" class="status" :class="outcome(row)">{{ message(outcome(row)) }}</span>
            <small v-else-if="started" class="muted" :class="note(row)">{{ message(note(row)) }}</small>
            <Icon name="chevron-down" class="muted disclosure" />
          </summary>
          <div class="body stack">
            <p class="raw">{{ row.citation.raw }}</p>
            <p v-if="row.duplicate" class="muted">{{ message('duplicate', row.duplicate) }}</p>
            <p v-if="row.error" role="alert">{{ message(row.error) }}</p>
            <template v-if="row.result">
              <p v-if="outcome(row) === 'suspected_not_found'">{{ message("reviewMissing") }}</p>
              <p v-else-if="row.result.verdict === 'parse_failed'">{{ message("parse_failed") }}</p>
              <p v-for="check in row.result.doi_checks" :key="check.doi" class="attempt">
                {{ message("doi_" + check.origin) }} ·
                <a :href="'https://doi.org/' + encodeURIComponent(check.doi).replaceAll('%2F', '/')" target="_blank" rel="noopener noreferrer">{{ check.doi }} ↗</a>
                · {{ message("doi_" + check.status) }}
                <span v-if="check.publisher != null"> · {{ message(check.publisher ? "publisherRead" : "publisherMissing") }}</span>
              </p>
              <VerificationSources v-if="row.result.web" :web="row.result.web" />
              <p v-for="note in modelNotes(row.result)" :key="note">{{ note }}</p>
              <p v-if="row.result.issues.length && row.result.verdict !== 'identifier_only'">{{ row.result.issues.map(key => message(key)).join(" · ") }}</p>
              <div class="row">
                <span v-for="(check, index) in row.result.checks" :key="index" class="attempt">
                  {{ sourceName(check.source) }} · {{ message(check.via) }} · {{ message(check.status) }} ({{ check.count }})
                </span>
              </div>
              <article v-for="(item, index) in candidates(row.result)" :key="index" class="candidate">
                <div class="row spread">
                  <strong>{{ item.sources?.length ? item.sources.map(sourceName).join(" + ") : sourceName(item.source) }} · {{ message(item.via) }}</strong>
                  <a v-if="item.link" :href="item.link" target="_blank" rel="noopener noreferrer">{{ message('sourceLink') }} ↗</a>
                </div>
                <div class="comparison num">
                  <span></span><b>{{ message('cited') }}</b><b>{{ message('record') }}</b>
                  <template v-for="field in fields" :key="field">
                    <template v-if="row.result.reference[field] || item[field]">
                      <span class="field-name" :class="item.differences.includes(field) ? 'failure' : 'muted'">{{ message(field) }}{{ item.differences.includes(field) ? ' ≠' : '' }}</span>
                      <span>{{ row.result.reference[field] || '—' }}</span>
                      <span>
                        <template v-if="field === 'year' && item.online_year && item.online_year !== item.year">
                          {{ message("issueYear") }} {{ item.year }}
                          <br /><small class="muted">{{ message("onlineYear") }} {{ item.online_year }}</small>
                        </template>
                        <template v-else>{{ item[field] || '—' }}</template>
                        <small v-if="item.missing?.includes(field)" class="muted"> · {{ message('unconfirmed') }}</small>
                        <small v-if="field === 'pages' && item.missing?.includes('last_page')" class="muted"> · {{ message('firstPageOnly') }}</small>
                        <small v-if="item.assisted?.includes(field)" class="muted"> · {{ message('assisted') }}</small>
                        <small v-if="item.field_sources?.[field] && (field === 'year' || field === 'pages')" class="muted"> · {{ sourceName(item.field_sources[field]) }}</small>
                      </span>
                    </template>
                  </template>
                </div>
              </article>
            </template>
            <div v-else class="fields">
              <label v-for="field in fields" :key="field" class="field">{{ message(field) }}
                <input v-model="row.citation[field]" class="input input-sm" :disabled="running || importing" @input="edit(row)" />
              </label>
            </div>
          </div>
        </details>
      </section>
      <div v-if="lastPage > 1" class="row spread">
        <button class="btn btn-outline" :disabled="page === 1" @click="page--">{{ message('previous') }}</button>
        <span>{{ page }} / {{ lastPage }}</span>
        <button class="btn btn-outline" :disabled="page === lastPage" @click="page++">{{ message('next') }}</button>
      </div>
    </template>
  </main>
</template>

<style scoped>
.verification { overflow-wrap: anywhere; }
.verification:not(.create) { max-width: 920px; margin: 0 auto; padding-block: 36px; }
.file-picker { position: relative; overflow: hidden; }
.file-picker input { position: absolute; inset: 0; width: 100%; opacity: 0; cursor: pointer; }
.file-picker:focus-within { outline: 2px solid var(--ring); }
.dropzone { border: 1px dashed var(--border); border-radius: var(--radius-lg); padding: 12px 14px; transition: border-color .15s, background-color .15s; }
.dropzone.active { border-color: var(--primary); background: var(--hover-subtle); }
.overview { box-shadow: var(--shadow-xs); font-variant-numeric: tabular-nums; }
.overview .card-header { align-items: center; flex-wrap: wrap; }
.overview .stack { gap: 8px; }
.overview .attention-toggle { height: 28px; padding: 0 8px; font-size: 12px; }
.overview .card-footer { row-gap: 12px; }
.options { column-gap: 20px; }
.options .cb:has(:disabled) { opacity: .5; cursor: not-allowed; }
.options a { text-decoration: underline; text-underline-offset: 3px; }
.actions { margin-left: auto; gap: 12px; font-size: 13px; }
.card-footer p { flex-basis: 100%; }
.spread { justify-content: space-between; }
.field, .select { min-width: 0; max-width: 100%; }
.segments { display: flex; width: 100%; height: 7px; background: var(--muted); border-radius: 999px; overflow: hidden; }
.legend { display: flex; align-items: center; flex-wrap: wrap; gap: 6px 8px; color: var(--muted-foreground); font-size: 12px; font-variant-numeric: tabular-nums; }
.legend-pill { display: inline-flex; align-items: center; gap: 6px; padding: 3px 9px; border-radius: 999px; border: 1px solid transparent; color: var(--muted-foreground); transition: background-color .15s, border-color .15s, color .15s; }
.legend-pill:hover:not(:disabled) { background: var(--hover-subtle); color: var(--foreground); }
.legend-pill.active { background: var(--muted); border-color: var(--border); color: var(--foreground); font-weight: 500; }
.legend-pill:disabled { opacity: .55; cursor: default; }
.legend i { width: 8px; height: 8px; border-radius: 50%; flex-shrink: 0; }
.segments span, .legend i { background: var(--tone); }
.entries { border: 1px solid var(--border); border-radius: var(--radius-lg); }
.entry + .entry { border-top: 1px solid var(--border); }
summary { cursor: pointer; display: grid; grid-template-columns: 4ch minmax(0, 1fr) auto auto; align-items: center; gap: 12px; padding: 16px; list-style: none; }
summary::-webkit-details-marker { display: none; }
summary:is(:hover, :focus-visible) { background: var(--hover-subtle); }
.entry:first-child summary { border-radius: var(--radius-lg) var(--radius-lg) 0 0; }
.entry:last-child:not([open]) summary { border-bottom-left-radius: var(--radius-lg); border-bottom-right-radius: var(--radius-lg); }
.disclosure { grid-column: 4; }
details[open] .disclosure { transform: rotate(180deg); }
.headline-col { display: flex; flex-direction: column; gap: 2px; min-width: 0; }
.headline { font-weight: 500; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }
.diff-hint { font-size: 12px; line-height: 16px; }
details[open] summary .diff-hint { display: none; }
.body { padding: 0 16px 16px; gap: 12px; }
.raw { white-space: pre-wrap; line-height: 1.5; color: var(--prose-foreground); }
.fields { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 10px; }
.fields .field:first-child { grid-column: 1 / -1; }
.status { font-size: 12px; font-weight: 500; line-height: 16px; border-radius: 999px; padding: 4px 8px; white-space: nowrap; }
.attempt { font-size: 12px; color: var(--muted-foreground); }
.verified { --tone: #16a34a; }
.inconclusive { --tone: #eab308; }
.suspected_not_found { --tone: #dc2626; }
html.dark .verified { --tone: #22c55e; }
html.dark .suspected_not_found { --tone: #ef4444; }
.status.verified { color: #166534; background: #dcfce7; }
.status.inconclusive { color: #854d0e; background: #fef3c7; }
.status.suspected_not_found { color: #991b1b; background: #fee2e2; }
html.dark .status.verified { color: #86efac; background: rgb(34 197 94 / .16); }
html.dark .status.inconclusive { color: #fde047; background: rgb(234 179 8 / .16); }
html.dark .status.suspected_not_found { color: #fca5a5; background: rgb(239 68 68 / .16); }
.failure { color: var(--destructive); }
.candidate { padding-top: 12px; border-top: 1px solid var(--border); }
.candidate a, .attempt a { text-decoration: underline; overflow-wrap: anywhere; }
.comparison { display: grid; grid-template-columns: minmax(58px, 14%) repeat(2, minmax(0, 1fr)); gap: 8px 16px; margin-top: 12px; font-size: 13px; line-height: 1.5; }
.field-name.failure { font-weight: 600; }
@media (max-width: 640px) {
  .verification:not(.create) { padding-block: 16px; }
  .comparison { grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 4px 12px; }
  .comparison > span:first-child { display: none; }
  .field-name { grid-column: 1 / -1; margin-top: 8px; font-weight: 500; }
  .overview .card-header { gap: 8px; }
  .overview .card-desc { font-size: 13px; }
  .fields { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  summary { grid-template-columns: 4ch minmax(0, 1fr) auto; padding: 12px; gap: 8px; }
  .disclosure { grid-area: 1 / 3; }
  .status, summary small { grid-column: 2; width: fit-content; }
}
</style>
