<script setup lang="ts">
import { computed, ref, watch, watchEffect } from "vue";
import { useUi } from "../../locales/ui";
import { setHeader } from "../workspace/state";
import { workspaceSettings } from "../settings/store";
import { download, fields, needsWeb, useBatch, type Row } from "./batch";
import { sources, useVerificationMessages } from "./messages";

const props = withDefaults(defineProps<{ maxRows?: number; metered?: boolean }>(), { maxRows: 500 });
const u = useUi();
const translate = useVerificationMessages();
const message = (key: string, n?: number) => ["limit", "invalid_count"].includes(key)
  ? translate(key).replace("500", String(props.maxRows)) : translate(key, n);
watchEffect(() => setHeader(u("verification")));
const { eligible, selected, paid, webProgress, extra, input, file, style, sheet, column, sheets, columns, rows, useModel, error, importing, active, running,
  completed, reset, preview, pause, run, recordId, loading } = useBatch();
const filter = ref("");
const searchReady = computed(() => Boolean(workspaceSettings.defaults?.search));
const aiTargets = computed(() => rows.value.filter(r => r.result && !r.duplicate && !r.result.web && r.result.model === "off"));
function cost(level: number) {
  return paid.value >= level ? message("freeRepeat") : message("topUp", level - paid.value);
}
const page = ref(1);
const pageSize = 25;
const retryable = computed(() => rows.value.some(row => row.error || (row.result?.verdict === "inconclusive" && !row.result.web)));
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
function state(row: Row) {
  return row.result?.verdict || (row.error ? "error" : row === rows.value[active.value] ? "checking" : "pending");
}
const counts = computed(() => {
  const totals: Record<string, number> = {};
  for (const row of rows.value) {
    const key = state(row);
    totals[key] = (totals[key] || 0) + 1;
  }
  return totals;
});
const filtered = computed(() => filter.value ? rows.value.filter(row => state(row) === filter.value) : rows.value);
const lastPage = computed(() => Math.max(1, Math.ceil(filtered.value.length / pageSize)));
const visible = computed(() => filtered.value.slice((page.value - 1) * pageSize, page.value * pageSize));
watch([filter, rows], () => { page.value = 1; });
watch(lastPage, limit => { page.value = Math.min(page.value, limit); });
watch(counts, totals => { if (!totals[filter.value]) filter.value = ""; });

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
      <section class="card overview">
        <div class="row spread">
          <h2 v-if="started" aria-live="polite">{{ message('checked') }} {{ completed }} / {{ rows.length }}</h2>
          <h2 v-else>{{ message('preview') }} ({{ rows.length }})</h2>
          <div class="row">
            <button v-if="!started" class="btn btn-ghost btn-sm" :disabled="importing" @click="reset">{{ message('back') }}</button>
            <RouterLink v-else-if="!running" class="btn btn-ghost btn-sm" to="/verification">{{ u('newVerification') }}</RouterLink>
            <template v-if="completed">
              <button class="btn btn-outline btn-sm" @click="download(rows, 'csv')">{{ message('exportCsv') }}</button>
              <button class="btn btn-outline btn-sm" @click="download(rows, 'json')">JSON</button>
            </template>
          </div>
        </div>
        <progress v-if="started" :value="completed" :max="rows.length"></progress>
        <div v-if="!started && columns.length" class="row">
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
        <label v-if="!started" class="row">
          <input v-model="useModel" type="checkbox" :disabled="importing" />
          {{ message('allowModel') }}
        </label>
        <div class="row spread">
          <span v-if="!started" class="muted">{{ message('editHint') }}</span>
          <select v-else v-model="filter" class="select inline" :aria-label="message('filter')">
            <option value="">{{ message('all') }} ({{ rows.length }})</option>
            <option v-for="(count, key) in counts" :key="key" :value="key">{{ message(key) }} ({{ count }})</option>
          </select>
          <button v-if="running" class="btn btn-outline" @click="pause">{{ message('pause') }}</button>
          <button v-else-if="completed < rows.length" class="btn" :disabled="importing" @click="run()">
            {{ started ? (message('resume')) : (message('run')) }}
          </button>
          <button v-else-if="retryable" class="btn btn-outline" @click="run(true)">{{ message('retry') }}</button>
        </div>
        <p v-if="error" class="failure" role="alert">{{ message(error) }}</p>
        <p v-else class="help">{{ message(started ? 'saved' : 'saveHint') }}</p>
      </section>
      <section v-if="started && (eligible.length || webProgress || aiTargets.length)" class="card cc stack" style="gap: 12px">
        <div v-if="aiTargets.length" class="row spread">
          <button type="button" class="btn btn-outline btn-sm" :disabled="running" @click="extra(aiTargets, false)">{{ message("upgrade") }}</button>
          <span v-if="props.metered" class="help">{{ cost(2) }}</span>
        </div>
        <template v-if="eligible.length || webProgress">
          <div class="row spread">
            <strong>{{ message("webMode") }} · {{ eligible.length }}</strong>
            <span v-if="props.metered" class="help">{{ cost(3) }}</span>
          </div>
          <p v-if="webProgress" role="status">{{ message("webProgress") }} {{ webProgress }}</p>
          <p v-else-if="!searchReady" class="help"><RouterLink to="/settings/models">{{ message("webMissing") }} ↗</RouterLink></p>
          <template v-else>
            <p class="help">{{ message("privacy") }}</p>
            <div class="row end">
              <button class="btn btn-outline btn-sm" :disabled="running || !selected.length" @click="extra(selected)">{{ message("lookupSelected") }} ({{ selected.length }})</button>
              <button class="btn btn-sm" :disabled="running" @click="extra(eligible)">{{ message("lookupAll") }} ({{ eligible.length }})</button>
            </div>
          </template>
        </template>
      </section>
      <section class="entries">
        <details v-for="row in visible" :key="rows.indexOf(row)" class="entry">
          <summary>
            <span class="muted">#{{ row.citation.row }}</span>
            <span class="headline">{{ row.result?.reference.title || row.citation.title || row.citation.raw }}</span>
            <span class="status" :class="state(row)">
              {{ message(state(row)) }}<template v-if="row.result?.issues.includes('last_page_unconfirmed')"> · {{ message('last_page_unconfirmed') }}</template>
            </span>
          </summary>
          <div class="body stack">
            <p class="raw">{{ row.citation.raw }}</p>
            <p v-if="row.duplicate" class="muted">{{ message('duplicate', row.duplicate) }}</p>
            <p v-if="row.error" role="alert">{{ message(row.error) }}</p>
            <template v-if="row.result">
              <div v-if="searchReady && needsWeb(row)" class="row spread">
                <label class="row"><input v-model="row.selected" type="checkbox" :disabled="running" />{{ message("selectWeb") }}</label>
                <button class="btn btn-sm btn-outline" :disabled="running" @click="extra([row])">
                  {{ message("lookupWeb") }}{{ props.metered ? " · " + cost(3) : "" }}
                </button>
              </div>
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
              <article v-for="(item, index) in row.result.candidates" :key="index" class="candidate">
                <div class="row spread">
                  <strong>{{ item.sources?.length ? item.sources.map(key => sources[key]).join(" + ") : sources[item.source] }} · {{ message(item.via) }}</strong>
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
                        <small v-if="item.field_sources?.[field] && (field === 'year' || field === 'pages')" class="muted"> · {{ sources[item.field_sources[field]] }}</small>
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
.overview { padding: 20px; gap: 12px; }
h2 { font-size: 18px; }
.spread { justify-content: space-between; }
.field, .select { min-width: 0; max-width: 100%; }
progress { width: 100%; height: 6px; accent-color: var(--primary); }
.entries { border: 1px solid var(--border); border-radius: var(--radius-lg); }
.entry + .entry, .candidate { border-top: 1px solid var(--border); }
summary { cursor: pointer; display: grid; grid-template-columns: auto 1fr auto auto; align-items: center; gap: 12px; padding: 16px; }
summary::after { content: "⌄"; color: var(--muted-foreground); }
details[open] summary::after { transform: rotate(180deg); }
.headline { font-weight: 500; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }
.body { padding: 0 16px 16px; gap: 12px; }
.raw { white-space: pre-wrap; background: var(--muted); padding: 12px; border-radius: var(--radius-md); }
.fields { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 10px; }
.fields .field:first-child { grid-column: 1 / -1; }
.status, .attempt { font-size: 12px; font-weight: 500; border-radius: var(--radius-sm); padding: 3px 8px; background: var(--muted); }
.verified, .identifier_only { color: #166534; background: #dcfce7; }
.metadata_mismatch, .inconclusive { color: #854d0e; background: #fef3c7; }
.identifier_conflict, .suspected_not_found, .error, .parse_failed { color: #991b1b; background: #fee2e2; }
.failure { color: var(--destructive); }
.candidate { padding-top: 12px; }
.candidate a { text-decoration: underline; }
.comparison { display: grid; grid-template-columns: minmax(58px, 14%) 1fr 1fr; gap: 8px; margin-top: 12px; font-size: 13px; }
@media (max-width: 640px) {
  .verification { padding-block: 16px; }
  .fields { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  summary { grid-template-columns: auto 1fr auto; padding: 12px; gap: 8px; }
  summary::after { grid-area: 1 / 3; }
  .status { grid-column: 2; width: fit-content; }
}
</style>
