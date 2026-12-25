<script setup lang="ts">
import { computed, ref, watch, watchEffect } from "vue";
import { useUi } from "../../locales/ui";
import { setHeader } from "../workspace/state";
import { workspaceSettings } from "../settings/store";
import Icon from "../../components/Icon.vue";
import UiSelect from "../../components/UiSelect.vue";
import { download, fields, useBatch, type Row } from "./batch";
import { sources, useVerificationMessages } from "./messages";

const props = withDefaults(defineProps<{ maxRows?: number; metered?: boolean }>(), { maxRows: 500 });
const emit = defineEmits<{ credits: [] }>();
const u = useUi();
const translate = useVerificationMessages();
const message = (key: string, n?: number) => ["limit", "invalid_count"].includes(key)
  ? translate(key).replace("500", String(props.maxRows)) : translate(key, n);
const sourceName = (key: string) => key === "publisher" ? message("publisher") : sources[key];
watchEffect(() => setHeader(u("verification")));
const { useWeb, webPending, paid, webProgress, input, file, style, sheet, column, sheets, columns, rows, useModel, error, importing, active, running,
  completed, reset, preview, pause, run, recordId, loading } = useBatch();
const filter = ref("");
const searchReady = computed(() => Boolean(workspaceSettings.defaults?.search));
const estimate = computed(() => useWeb.value ? 3 : useModel.value ? 2 : 1);
const page = ref(1);
const pageSize = 25;
const retryable = computed(() => rows.value.some(row => row.error || row.result?.verdict === "inconclusive"));
const started = computed(() => Boolean(recordId.value));
function modelNotes(result: NonNullable<Row["result"]>) {
  const notes = [];
  const parsing = result.parsing_model ?? result.model;
  if (parsing !== "off") notes.push(message("model_" + parsing));
  if (result.wording_model === "unavailable" && parsing !== "unavailable") notes.push(message("model_unavailable"));
  if (result.wording_model === "fallback") notes.push(message("wording_fallback"));
  if (result.wording_model === "assisted" && !result.issues.includes("model_matched")) notes.push(message("wording_assisted"));
  return notes;
}
function outcome({ result }: Row) {
  if (!result) return "";
  if (result.verdict === "verified" || result.verdict === "identifier_only") return "verified";
  if (result.verdict === "suspected_not_found") return "suspected_not_found";
  // Saved inconclusive results can include unrelated title hits alongside a failed provider.
  if (result.verdict === "inconclusive" && !result.reference.uncertain &&
      result.checks.some(check => check.status === "no_match" && (!result.reference.title || check.via === "title")) &&
      !result.checks.some(check => ["found", "partial", "invalid"].includes(check.status)) &&
      !candidates(result).length && !result.web?.sources.some(source => source.fields?.length)) {
    return "suspected_not_found";
  }
  return "inconclusive";
}
function candidates(result: NonNullable<Row["result"]>) {
  if (result.verdict !== "inconclusive" && result.verdict !== "suspected_not_found") return result.candidates;
  return result.candidates.filter(item => item.via !== "title" || item.similarity >= 0.65 || item.matches?.includes("title"));
}
function note(row: Row) {
  if (row.error) return "error";
  if (row.result) return row.result.verdict;
  return row === rows.value[active.value] ? "checking" : "pending";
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
watch([filter, recordId], () => { page.value = 1; });
watch(paid, value => { if (props.metered && value) emit("credits"); });
watch(lastPage, limit => { page.value = Math.min(page.value, limit); });
watch(filters, options => { if (options.some(o => o.value === filter.value && o.disabled)) filter.value = ""; });

function chooseFile(event: Event) {
  const picker = event.target as HTMLInputElement;
  file.value = picker.files?.[0];
  picker.value = "";  // Lets the same file be chosen again after it is removed.
  reset();
}
function edit(row: Row) {
  row.citation.uncertain = false;
  row.result = undefined;
  row.duplicate = undefined;
  row.error = undefined;
}
</script>

<template>
  <main class="page verification">
    <p v-if="loading" role="status">{{ message("loading") }}</p>
    <p v-else-if="recordId && !rows.length" role="alert">{{ message("loadFailed") }}</p>
    <form v-else-if="!rows.length" class="card create-card" @submit.prevent="preview">
      <div class="ch">
        <h2>{{ message('importTitle') }}</h2>
      </div>
      <div class="cc">
        <label class="field">
          <span class="label">{{ message('style') }}</span>
          <select v-model="style" class="select" :disabled="importing">
            <option value="auto">{{ message('autoDetect') }}</option>
            <option value="apa">APA</option><option value="mla">MLA</option>
            <option value="chicago">Chicago</option><option value="gb">GB/T 7714</option>
            <option value="vancouver">Vancouver</option><option value="ama">AMA</option>
          </select>
        </label>
        <label v-if="!file" class="field">
          <span class="label">{{ message('paste') }}</span>
          <textarea v-model="input" class="input textarea" rows="7" :disabled="importing"
            placeholder="LeCun, Y., Bengio, Y., & Hinton, G. (2015). Deep learning. Nature, 521, 436–444. https://doi.org/10.1038/nature14539&#10;arXiv:1706.03762"></textarea>
        </label>
        <div class="field">
          <div class="row">
            <label class="file-picker btn btn-outline btn-sm">
              {{ message('file') }}
              <input type="file" :disabled="importing" accept=".bib,.bibtex,.ris,.xlsx,.csv,.tsv,.txt" @change="chooseFile" />
            </label>
            <template v-if="file">
              <span>{{ file.name }}</span>
              <button class="btn btn-ghost btn-sm" type="button" :disabled="importing" @click="file = undefined">{{ message('remove') }}</button>
            </template>
            <span v-else class="muted">BibTeX · Excel (.xlsx) · CSV · TSV · RIS · TXT</span>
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
            <template v-if="completed">
              <button class="btn btn-outline btn-sm" @click="download(rows, 'csv')">{{ message('exportCsv') }}</button>
              <button class="btn btn-outline btn-sm" @click="download(rows, 'json')">JSON</button>
            </template>
          </div>
        </div>
        <div v-if="started" class="card-content stack">
          <div class="segments" role="progressbar" :aria-label="message('checked')" :aria-valuenow="completed"
               :aria-valuemax="rows.length" :aria-valuetext="filters.slice(1).map(item => item.label).join(' · ')">
            <span v-for="(count, key) in counts" :key="key" :class="key"
                  :style="{ width: (count / rows.length * 100) + '%' }"></span>
          </div>
          <div class="legend">
            <span v-for="(count, key) in counts" :key="key"><i :class="key"></i>{{ message(key) }} {{ count }}</span>
          </div>
          <p v-if="webProgress" role="status">{{ message("webProgress") }} {{ webProgress }}</p>
          <p v-if="running" class="help">{{ message("background") }}</p>
        </div>
        <div v-if="!started && columns.length" class="card-content row">
          <label v-if="sheets.length" class="field">{{ message('sheet') }}
            <select v-model="sheet" class="select" :disabled="importing" @change="column = -1; preview()">
              <option v-for="(name, index) in sheets" :key="index" :value="index">{{ name }}</option>
            </select>
          </label>
          <label class="field">{{ message('column') }}
            <select v-model="column" class="select" :disabled="importing" @change="preview">
              <option :value="-1">{{ message('autoColumn') }}</option>
              <option v-for="(name, index) in columns" :key="index" :value="index">{{ index + 1 }} · {{ name }}</option>
            </select>
          </label>
        </div>
        <div v-if="!started" class="card-footer spread">
          <div class="row options">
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
              <label class="cb">
                <input v-model="useWeb" type="checkbox" :disabled="importing || (!searchReady && !useWeb)" />
                <span class="box"><Icon name="check" /></span>{{ message("useWeb") }}
              </label>
              <RouterLink v-if="!searchReady || error === 'web_changed'" class="help" to="/settings/models?task=verify">{{ message("configureWeb") }} ↗</RouterLink>
              <span v-if="metered && useWeb && paid < 3" class="muted">{{ message("estimate", 3) }}</span>
            </template>
            <button v-if="running" class="btn btn-outline" @click="pause">{{ message('pause') }}</button>
            <button v-else-if="useWeb && error === 'web_changed'" class="btn" :disabled="importing || !searchReady" @click="run(true)">{{ message('confirmWebChange') }}</button>
            <button v-else-if="completed < rows.length || webPending" class="btn" :disabled="importing" @click="run()">{{ message('resume') }}</button>
            <button v-else-if="retryable" class="btn btn-outline" :disabled="importing" @click="run(true)">{{ message('retry') }}</button>
          </div>
          <p v-if="!running && useWeb" class="help">{{ message("privacy") }}</p>
        </div>
        <p v-if="error" class="card-content failure" role="alert">{{ message(error) }}</p>
      </section>
      <section class="entries">
        <details v-for="row in visible" :key="rows.indexOf(row)" class="entry">
          <summary>
            <span class="muted">#{{ row.citation.row }}</span>
            <span class="headline">{{ row.result?.reference.title || row.citation.title || row.citation.raw }}</span>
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
              <article v-if="row.result.web" class="candidate stack">
                <strong>{{ message("webChecked") }} · {{ row.result.web.provider }} · {{ row.result.web.model }}</strong>
                <small class="muted">{{ new Date(row.result.web.checked_at).toLocaleString() }}</small>
                <p v-if="!row.result.web.sources.length" class="muted">{{ message("no_evidence") }}</p>
                <div v-for="source in row.result.web.sources" :key="source.url">
                  <a :href="source.url" target="_blank" rel="noopener noreferrer">{{ source.title }} ↗</a>
                  <small class="muted"> · {{ source.fields?.length ? source.fields.map(k => message(k)).join(" · ") : message("webLead") }}</small>
                </div>
              </article>
              <p v-for="note in modelNotes(row.result)" :key="note">{{ note }}</p>
              <p v-if="row.result.issues.length && row.result.verdict !== 'identifier_only'">{{ row.result.issues.map(key => message(key)).join(" · ") }}</p>
              <div class="row">
                <span v-for="(check, index) in row.result.checks" :key="index" class="attempt">
                  {{ sources[check.source] }} · {{ message(check.via) }} · {{ message(check.status) }} ({{ check.count }})
                </span>
              </div>
              <article v-for="(item, index) in candidates(row.result)" :key="index" class="candidate">
                <div class="row spread">
                  <strong>{{ item.sources?.length ? item.sources.map(sourceName).join(" + ") : sourceName(item.source) }} · {{ message(item.via) }}</strong>
                  <a v-if="item.link" :href="item.link" target="_blank" rel="noopener noreferrer">{{ message('sourceLink') }} ↗</a>
                </div>
                <div class="comparison">
                  <span></span><b>{{ message('cited') }}</b><b>{{ message('record') }}</b>
                  <template v-for="field in fields" :key="field">
                    <template v-if="row.result.reference[field] || item[field]">
                      <span :class="item.differences.includes(field) ? 'failure' : 'muted'">{{ message(field) }}{{ item.differences.includes(field) ? ' ≠' : '' }}</span>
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
.verification { max-width: 920px; margin: 0 auto; padding-block: 36px; overflow-wrap: anywhere; }
.create-card { max-width: 730px; width: 100%; margin: 0 auto; }
.file-picker { position: relative; overflow: hidden; }
.file-picker input { position: absolute; inset: 0; width: 100%; opacity: 0; cursor: pointer; }
.file-picker:focus-within { outline: 2px solid var(--ring); }
.overview .card-header { align-items: center; flex-wrap: wrap; }
.overview .card-footer { row-gap: 12px; }
.options { column-gap: 20px; }
.options .cb:has(:disabled) { opacity: .5; cursor: not-allowed; }
.options a { text-decoration: underline; text-underline-offset: 3px; }
.actions { margin-left: auto; gap: 12px; font-size: 13px; }
.card-footer p { flex-basis: 100%; }
.spread { justify-content: space-between; }
.field, .select { min-width: 0; max-width: 100%; }
.segments { display: flex; width: 100%; height: 7px; background: var(--muted); border-radius: 999px; overflow: hidden; }
.legend { display: flex; align-items: center; flex-wrap: wrap; gap: 6px 16px; color: var(--muted-foreground); font-size: 12px; font-variant-numeric: tabular-nums; }
.legend span { display: inline-flex; align-items: center; gap: 6px; }
.legend i { width: 8px; height: 8px; border-radius: 50%; }
.segments span, .legend i { background: var(--tone); }
.entries { border: 1px solid var(--border); border-radius: var(--radius-lg); }
.entry + .entry, .candidate { border-top: 1px solid var(--border); }
summary { cursor: pointer; display: grid; grid-template-columns: auto minmax(0, 1fr) auto auto; align-items: center; gap: 12px; padding: 16px; }
.disclosure { grid-column: 4; }
details[open] .disclosure { transform: rotate(180deg); }
.headline { font-weight: 500; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }
.body { padding: 0 16px 16px; gap: 12px; }
.raw { white-space: pre-wrap; background: var(--muted); padding: 12px; border-radius: var(--radius-md); }
.fields { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 10px; }
.fields .field:first-child { grid-column: 1 / -1; }
.status { font-size: 12px; font-weight: 500; border-radius: var(--radius-sm); padding: 3px 8px; }
.attempt { font-size: 12px; color: var(--muted-foreground); }
.verified { --tone: #16a34a; color: #166534; background: #dcfce7; }
.inconclusive { --tone: #eab308; color: #854d0e; background: #fef3c7; }
.suspected_not_found { --tone: #dc2626; color: #991b1b; background: #fee2e2; }
.failure { color: var(--destructive); }
.candidate { padding-top: 12px; }
.candidate a, .attempt a { text-decoration: underline; overflow-wrap: anywhere; }
.comparison { display: grid; grid-template-columns: minmax(58px, 14%) 1fr 1fr; gap: 8px; margin-top: 12px; font-size: 13px; }
@media (max-width: 640px) {
  .verification { padding-block: 16px; }
  .overview .card-header { gap: 8px; }
  .overview .card-desc { font-size: 13px; }
  .fields { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  summary { grid-template-columns: auto 1fr auto; padding: 12px; gap: 8px; }
  .disclosure { grid-area: 1 / 3; }
  .status, summary small { grid-column: 2; width: fit-content; }
}
</style>
